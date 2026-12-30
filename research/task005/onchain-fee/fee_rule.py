"""Aerodrome Slipstream WETH/USDC (Base) fees derived from Swap events, and a test of the fee rule across weeks.
uv run --with duckdb --with numpy python fee_rule.py DATA_ROOT OUT.json   (read-only on the data)
Fee = 1 - (input implied by the price move at constant liquidity) / (input paid). Swaps whose active liquidity
differs from the previous swap's are not usable. The rule is fitted on the first week only."""
import datetime as D, json, sys
import duckdb, numpy as np

S, U = "0xb2cc224c1c9fee385f8ad6a55b4d94e92359dc59", "0xd0b53d9277642d899df5c87a3966a349a798f224"
WEEKS = ["2025-09-08", "2025-05-05", "2025-07-14", "2025-12-08", "2026-03-09", "2026-06-08"]
con = duckdb.connect()
con.execute("set threads=3; set memory_limit='5GB'")


def swaps(pool, t0):
    d0, d1 = D.datetime.fromtimestamp(t0, D.timezone.utc), D.datetime.fromtimestamp(t0 + 7 * 86400 - 1, D.timezone.utc)
    f = [f"{sys.argv[1]}/base/raw/pool_events/chain_id=8453/event=Swap/year={y}/month={m:02d}/*.parquet" for y, m in sorted({(d0.year, d0.month), (d1.year, d1.month)})]
    r = con.execute(f"""select block_timestamp t, cast(decoded_json->>'amount0' as double) a0, cast(decoded_json->>'amount1' as double) a1,
        cast(decoded_json->>'sqrtPriceX96' as double)/pow(2,96) p, cast(decoded_json->>'liquidity' as double) l
        from read_parquet({f}, hive_partitioning=false) where pool_address='{pool}' and block_timestamp>={t0 - 3600} and block_timestamp<{t0 + 7 * 86400}
        order by block_number, transaction_index, log_index""").fetchnumpy()
    return {k: np.asarray(v, float) for k, v in r.items()}


def fees(x):
    p0, p, L = x["p"][:-1], x["p"][1:], x["l"][1:]
    a0, a1 = x["a0"][1:], x["a1"][1:]
    ok = (x["l"][:-1] == L) & (p != p0) & (np.abs(a1) > 1e8)
    with np.errstate(all="ignore"):
        fee = np.where(a0 > 0, 1 - L * (1 / p - 1 / p0) / a0, 1 - L * (p - p0) / a1) * 1e6
    return np.concatenate([[False], ok]), np.concatenate([[np.nan], fee])


def deviation(x, w=600):
    """|tick before the swap - time-weighted average tick over the last w seconds|, using earlier blocks for the average"""
    tk = np.floor(2 * np.log(x["p"]) / np.log(1.0001))
    t = x["t"]
    last = np.append(t[1:] != t[:-1], True)
    T, K = t[last], tk[last]
    cum = np.concatenate([[0], np.cumsum(K[:-1] * np.diff(T))])

    def at(s):
        i = np.searchsorted(T, s, "right") - 1
        j = np.maximum(i, 0)
        return np.where(i >= 0, cum[j] + K[j] * (s - T[j]), np.nan)
    pre = np.concatenate([[np.nan], tk[:-1]])
    i = np.searchsorted(T, t, "left") - 1  # last tick of an earlier second
    now = np.where(i >= 0, cum[np.maximum(i, 0)] + K[np.maximum(i, 0)] * (t - T[np.maximum(i, 0)]), np.nan)
    return np.abs(pre - (now - at(t - w)) / w)


out, rule = {}, None
for wk in WEEKS:
    t0 = int(D.datetime.fromisoformat(wk + "T00:00:00+00:00").timestamp())
    x = swaps(S, t0)
    if len(x["t"]) < 1000:
        out[wk] = {"swaps": len(x["t"])}
        continue
    ok, fee = fees(x)
    dev = deviation(x)
    m = ok & (x["t"] >= t0) & np.isfinite(dev) & np.isfinite(fee)
    f, d = fee[m], dev[m]
    cap = float(np.quantile(f, .999))
    lo = f < cap - 5
    b, a = np.polyfit(d[lo & (d < 40)], f[lo & (d < 40)], 1)
    for _ in range(20):  # trimmed line through the uncapped part
        k = (np.abs(f - np.minimum(a + b * d, cap)) < 20) & lo
        if k.sum() > 1000 and np.ptp(d[k]) > 1:
            b, a = np.polyfit(d[k], f[k], 1)
    own = f - np.minimum(a + b * d, cap)
    if rule is None:
        rule = {"base": float(a), "slope": float(b), "cap": cap}
    pred = np.minimum(rule["base"] + rule["slope"] * d, rule["cap"])
    e = f - pred
    y = swaps(U, t0)
    ko, fu = fees(y)
    ko &= (y["t"] >= t0) & np.isfinite(fu)
    n = int((x["t"] >= t0).sum())
    mn = (x["t"][m] // 60).astype(int)
    um = np.unique(mn)
    med = np.array([np.median(z) for z in np.split(f, np.flatnonzero(np.diff(mn)) + 1)])
    adj = np.diff(um) == 1
    out[wk] = {"swaps": n, "usable_share": float(m.sum() / n), "fee_ppm_quantiles_1_5_50_95_99": np.quantile(f, [.01, .05, .5, .95, .99]).tolist(), "share_at_minimum": float((f < np.quantile(f, .01) + 1).mean()), "share_at_cap": float((f > cap - 1).mean()), "q999": cap,
               "rule_from_first_week": {"within_5ppm": float((np.abs(e) < 5).mean()), "median_abs_error": float(np.median(np.abs(e))), "r2_all_usable": float(1 - (e ** 2).sum() / ((f - f.mean()) ** 2).sum())},
               "own_line": {"intercept": float(a), "slope": float(b), "within_5ppm": float((np.abs(own) < 5).mean()), "median_abs_error": float(np.median(np.abs(own))), "r2_all_usable": float(1 - (own ** 2).sum() / ((f - f.mean()) ** 2).sum()), "corr_fee_deviation": float(np.corrcoef(f, d)[0, 1])}, "minute_median_autocorrelation": float(np.corrcoef(med[1:][adj], med[:-1][adj])[0, 1]),
               "control_uniswap_500ppm": {"usable": int(ko.sum()), "quantiles_1_50_99": np.quantile(fu[ko], [.01, .5, .99]).tolist()}}
    print(wk, json.dumps(out[wk]), flush=True)
json.dump({"rule": rule, "weeks": out}, open(sys.argv[2], "w"), indent=1)
print(rule)
