"""analyze.py A|B RUNDIR SEED_BASE N -> analysis.json. Rules: the two protocols."""
import json, sys
from pathlib import Path
from statistics import NormalDist
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import tune as T

X, D, BASE, N = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
COMP = ["slippage_ex_fee_bps", "fee_bps", "gas_bps", "drift_bps"]
O, SEL = T.O, json.load(open(D / "selection.json"))
z = lambda k: NormalDist().inv_cdf(1 - .025 / k)


def load(c):
    e = pd.read_csv(D / f"{c}_episodes.csv", dtype={"actions": str})
    assert (e.completion_rate - 1).abs().max() < 1e-9 and e.terminal_penalty_bps.abs().max() == 0
    assert (e.shortfall_bps - e[COMP].sum(axis=1)).abs().max() < 1e-6
    g = {k: d.sort_values("seed") for k, d in e.groupby(["agent_order", "policy"])}
    assert all((d.seed.to_numpy() == np.arange(BASE, BASE + N)).all() for d in g.values())
    return g


def level(d):
    return {"mean": d.shortfall_bps.mean()} | {q: d[q].mean() for q in COMP} | {
        "steps_bought_by_the_rule": (d.actions.str.len() - d.actions.str.count("0")).mean(), "forced_share": d.forced_qty_frac.mean(), "orders_with_forced": (d.forced_qty_frac > 1e-9).mean()}


def diff(a, b, k):
    x = a.shortfall_bps.to_numpy() - b.shortfall_bps.to_numpy()
    m, se = x.mean(), x.std(ddof=1) / len(x) ** .5
    return {"d": m, "se": se, "lo": m - z(k) * se, "hi": m + z(k) * se}


def curve(c, o):
    d, col = T.table(D, c, "quad", o)
    d = d.sort_values(col)
    x, r = d[col].to_numpy(), (d["mean"] - d["mean"].min()).to_numpy()
    best = SEL[c][o]["quad"]["coef"]
    b = x[np.argmin(r)]
    assert abs(b - best) <= 1e-9 * max(b, 1)
    q, out = SEL[c][o], {"best": b}
    for w in (.5, 1.):
        i = np.flatnonzero(r <= w)
        out[f"within_{w}"] = {"lowest": x[i[0]], "highest": x[i[-1]], "values": len(i), "contiguous": bool(len(i) == i[-1] - i[0] + 1),
                             "at_top_of_grid": bool(i[-1] == len(x) - 1), "multiples_of_O": [x[i[0]] / b, x[i[-1]] / b] if b else None} | {f"{n}_inside": bool(x[i[0]] <= q[n] <= x[i[-1]]) for n in "PUS"}
    up, dn = r[(x > b) & (x <= 2 * b)], r[(x < b) & (x >= b / 2)]
    # costly at every value from some point out to the limit: the outermost one decides
    out["bounded_above"], out["bounded_below"] = bool(len(up) and up[-1] > 1), bool(b > 0 and len(dn) and dn[0] > 1)
    j = np.searchsorted(x, q["P"])
    out["neighbours_of_P"] = [{"chi": x[i], "regret": r[i]} for i in (j - 1, j) if 0 <= i < len(x)]
    return out


def a():
    out = {"z": z(39), "cells": {}}
    for c in T.CELLS["A"]:
        g = load(c)
        out["cells"][c] = {}
        for o in O:
            p = {n: g[o, n] for n in "PUOSF"}
            q0, best = SEL[c][o], SEL[c][o]["quad"]["coef"]
            edge = ["quad", o] in SEL[c]["still_at_upper_edge"]
            r = {"coef": {n: SEL[c][o][n] for n in "PUSF"} | {"O": SEL[c][o]["quad"]["coef"]}, "level": {n: level(d) for n, d in p.items()},
                 "P_over_O": q0["P"] / best if best else None,
                 "P-O": diff(p["P"], p["O"], 39), "U-O": diff(p["U"], p["O"], 39), "S-O": diff(p["S"], p["O"], 39), "U-P": diff(p["U"], p["P"], 39),
                 "S-P": diff(p["S"], p["P"], 39), "F-O": diff(p["F"], p["O"], 1), "retuned_at_upper_edge": edge, "tuning_curve": curve(c, o)}
            use = lambda q: "useful" if q["hi"] < 1 and not edge else "materially wrong" if q["lo"] > 1 else "undetermined"
            r["P_label"], r["S_label"] = use(r["P-O"]), use(r["S-O"])
            r["power"] = "informative" if r["U-O"]["lo"] > 1 else "flat" if r["U-O"]["hi"] < 1 and not edge else "undetermined"
            r["share_of_U_regret_removed"] = 1 - r["P-O"]["d"] / r["U-O"]["d"] if r["power"] == "informative" else None
            out["cells"][c][o] = r
    t = {(c, o): out["cells"][c][o] for c in ("h15", "h30", "h90") for o in O}
    P, W = [r["P_label"] for r in t.values()], [r["power"] for r in t.values()]
    inf = sorted({c for (c, _), r in t.items() if r["power"] == "informative"})
    allu = P.count("useful") == 9
    out["informative_horizons"] = inf
    out["outcome"] = ("not supported" if "materially wrong" in P else "supported" if allu and {"h15", "h90"} <= set(inf) else "partly tested" if allu and inf
                      else "uninformative" if allu and W.count("flat") == 9 else "unresolved")
    s15 = [out["cells"]["h15"][o]["S-P"] for o in O]
    out["separated_from_proportional"] = any(r["S_label"] != "useful" for r in t.values()) and any(q["lo"] > 0 for q in s15)
    out["proportional_better_at_15"] = [o for o, q in zip(O, s15) if q["hi"] < 0]
    return out


def b():
    g, out = load("fee"), {"z": z(9), "cells": {}}
    names = [l.split(":")[:2] for l in (D / "policies_fee.txt").read_text().splitlines()]
    st = np.memmap(D / "fee_steps.f32", dtype="<f4", mode="r").reshape(-1, 50, 12)
    # episodes come policy by policy or seed by seed; read the order from the file
    e = pd.read_csv(D / "fee_episodes.csv", usecols=["policy", "agent_order", "seed"])
    assert len(e) == len(st) == len(names) * N
    for o in O:
        p = {n: g[o, n] for n in ("quad", "lin", "fquad", "flin", "slices")}
        r = {"selected": SEL["fee"][o], "level": {n: level(d) for n, d in p.items()}, "compare": {}, "fee": {}}
        for k, (x, y) in {"lin-quad": ("lin", "quad"), "flin-fquad": ("flin", "fquad"), "slices-fquad": ("slices", "fquad")}.items():
            q = diff(p[x], p[y], 9)
            r["compare"][k] = q | {"reading": "favours the rule" if q["lo"] > 0 else "favours the alternative" if q["hi"] < 0 else "unresolved"}
        for n in p:
            s = np.asarray(st[((e.policy == n) & (e.agent_order == o)).to_numpy()], dtype=float)
            fee = s[:, :, 7:9] * 1e6
            k = np.log(s[:, :, [0]] * (1 + s[:, :, 9:11] / 1e4)) / np.log(1.0001)
            pad = np.concatenate([np.repeat(k[:, :1], 9, 1), k], 1)
            avg = np.mean([pad[:, 9 - j:59 - j] for j in range(10)], 0)
            d = np.abs(k - avg)
            err = np.abs(fee - np.minimum(325 + 3 * d, 550)).max()
            assert err < .05, err  # ppm; the records hold single precision
            w, qty = s[:, :, 2:4], s[:, :, 2:4].sum()
            r["fee"][n] = {"quantiles_d_5_25_50_75_95": np.quantile(d, [.05, .25, .5, .75, .95]).tolist(), "mean_fee_ppm": fee.mean(), "share_at_cap": (fee >= 549.99).mean(),
                           "quantiles_fee_ppm_5_25_50_75_95": np.quantile(fee, [.05, .25, .5, .75, .95]).tolist(), "mean_fee_paid_ppm": (w * fee).sum() / qty, "bought_at_cap": w[fee >= 549.99].sum() / qty, "largest_fee_error_ppm": err}
        out["cells"][o] = r
    return out


json.dump({"A": a, "B": b}[X](), open(D / "analysis.json", "w"), indent=1, default=lambda v: v.item())
