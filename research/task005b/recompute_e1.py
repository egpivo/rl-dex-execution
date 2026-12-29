"""Independent recomputation of E1's daily Bybit realized variance from raw quotes. Shares no code with E1.
uv run --with duckdb --with numpy python recompute_e1.py BBO.parquet COVERAGE.parquet OUT.csv"""
import csv, datetime as D, hashlib, sys
import duckdb, numpy as np

src, cov, out = sys.argv[1:4]
con = duckdb.connect()
con.execute("set threads=4; set memory_limit='6GB'; set preserve_insertion_order=false")
T0, N = int(D.datetime(2024, 1, 1, tzinfo=D.timezone.utc).timestamp()) * 1000, 948
q = con.execute(f"""with a as (select epoch_us(cast(replace(time_exchange,'Z','') as timestamp)) us, (bid_px+ask_px)/2 mid from read_parquet('{src}')
   where bid_px > 0 and ask_px >= bid_px)
   select cast(ceil(round(us/1000.0)/60000) as bigint) b, arg_max(mid, us) mid, max(round(us/1000.0)) ms from a group by b order by b""").fetchnumpy()
g = T0 + 60000 * np.arange(N * 1440)
i = np.searchsorted(q["b"], g // 60000, "right") - 1
ok = i >= 0
mid = np.where(ok, q["mid"][i], np.nan)
mid[(g - q["ms"][i] > 60000) | ~ok] = np.nan
r = np.diff(np.log(mid.reshape(N, 1440)), axis=1)
n = np.isfinite(r).sum(1)
rv = np.where(n >= .95 * 1439, np.nansum(r ** 2, 1) * 1439 / np.maximum(n, 1), np.nan)
c = {str(d)[:10]: (k, p) for d, k, p in con.execute(f"select date_utc, quote_count, qa_pass from read_parquet('{cov}') where exchange_id='bybit'").fetchall()}
h = hashlib.sha256()
with open(src, "rb") as f:
    while b := f.read(1 << 24):
        h.update(b)
print("source sha256", h.hexdigest())
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["day", "valid_returns", "rv1_any", "eligible"])
    for k in range(N):
        d = str(D.date(2024, 1, 1) + D.timedelta(k))
        x = c.get(d, (0, False))
        w.writerow([d, n[k], rv[k], int(bool(x[1]) and (x[0] or 0) >= 50000)])
