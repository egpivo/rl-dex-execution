"""analyze.py EPISODES.csv STEPS.f32 COARSE.csv OUT.json. Rules: PROTOCOL.md."""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd

_s = importlib.util.spec_from_file_location("t2", Path(__file__).resolve().parents[1] / "task002/analyze.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)
boot, cvar, ci, COMP = t2.boot, t2.cvar, t2.ci, t2.COMP
F = ["LI", "LW", "QI", "QW"]
STAT = {"J_0.25": lambda m, c: .75 * m + .25 * c, "mean": lambda m, c: m, "cvar95": lambda m, c: c}


def one(order):
    ep = pd.read_csv(sys.argv[1], dtype={"actions": str})
    st = np.memmap(sys.argv[2], "<f4", "r").reshape(len(ep), 50, 12)
    g = {p: d.sort_values("seed") for p, d in ep[ep.agent_order == order].groupby("policy")}
    ref = next(iter(g.values())).seed.to_numpy()
    assert all((d.seed.to_numpy() == ref).all() for d in g.values())
    x = {p: d.shortfall_bps.to_numpy() for p, d in g.items()}
    bm, bv = boot(x, 4000, 20261231)
    R = {"policies": {}, "pairs": {}, "factorial": {}}
    for p, d in g.items():
        a = np.asarray(st[d.index.to_numpy()], float)
        qty = a[:, :, 2] + a[:, :, 3]
        left = (a[:, :, 1] - qty) / 50
        q = np.minimum(a[:, :, 9] + a[:, :, 7] * 1e4, a[:, :, 10] + a[:, :, 8] * 1e4)
        bought = (qty * q).sum(1) / 50
        w = np.argsort(-x[p])[:500]
        R["policies"][p] = {"mean": x[p].mean(), "sd": x[p].std(ddof=1), "cvar95": cvar(x[p]), "J_0.25": .75 * x[p].mean() + .25 * cvar(x[p]), "exposure_m": (left.clip(0) ** 2).mean(),
                            "components": {c: d[c].mean() for c in COMP}, "forced_qty": d.forced_qty_frac.mean(), "forced_cost": d.forced_total_bps.mean(), "remaining": (a[:, :, 1] / 50).mean(0).tolist(),
                            "trades": (qty > 0).sum(1).mean(), "last5_share": (qty[:, -5:].sum(1) / 50).mean(), "largest_step_share": (qty.max(1) / 50).mean(),
                            "quote_paid": bought.mean(), "quote_average": q.mean(), "timing_gain": (q.mean(1) - bought).mean(), "beyond_marginal_quote": (d.slippage_ex_fee_bps + d.fee_bps).mean() - bought.mean(),
                            "fee_rate_paid": 1e4 * (a[:, :, 5].sum(1) / a[:, :, 4].sum(1)).mean(), "worst5pct_exposure": (left.clip(0) ** 2).mean(1)[w].mean()}
    d = lambda p, q: {k: {"d": f(x[p].mean() - x[q].mean(), cvar(x[p]) - cvar(x[q])), "ci95": ci(f(bm[p] - bm[q], bv[p] - bv[q]))} for k, f in STAT.items()}
    for s in ("J", "mean"):
        n = {f: f"{f}_{s}" for f in F}
        R["pairs"][s] = {f"{a}-{b}": d(n[a], n[b]) for a, b in (("QW", "LW"), ("QI", "LI"), ("LW", "LI"), ("QW", "QI"), ("QW", "LI"), ("LW", "QI"))}
        i = lambda m, c, f: f(m[n["QW"]] - m[n["LW"]] - m[n["QI"]] + m[n["LI"]], c[n["QW"]] - c[n["LW"]] - c[n["QI"]] + c[n["LI"]])
        R["factorial"][s] = {"interaction": {k: {"d": i({p: x[p].mean() for p in x}, {p: cvar(x[p]) for p in x}, f), "ci95": ci(i(bm, bv, f))} for k, f in STAT.items()}}
    R["anchors"] = {f"{a}-{b}": d(a, b) for a, b in (("QW_J", "t3_aware"), ("LI_J", "t3_retuned"), ("LW_J", "published"), ("QI_J", "published"), ("QW_J", "published"), ("LI_J", "published"))}
    return order, R


if __name__ == "__main__":
    ep = pd.read_csv(sys.argv[1], usecols=["seed", "shortfall_bps", "terminal_penalty_bps", "completion_rate", *COMP])
    out = {"seeds": [int(ep.seed.min()), int(ep.seed.max())], "rows": len(ep), "max_reconciliation_error": float((ep.shortfall_bps - ep[COMP].sum(axis=1) - ep.terminal_penalty_bps).abs().max()), "min_completion": float(ep.completion_rate.min())}
    with ProcessPoolExecutor(3) as ex:
        out.update(ex.map(one, ["before", "random", "after"]))
    t = pd.read_csv(sys.argv[3])
    B = [0, .05, .1, .15, .2, .25, .3, .4]
    out["exposure_matched"] = {o: {f: {f"{lo}-{hi}": (float(z["mean"].min()) if len(z) else None) for lo, hi in zip(B, B[1:]) for z in [d[(d.mean_sq_remaining >= lo) & (d.mean_sq_remaining < hi)]]}
                                   for f, d in t[t.agent_order == o].groupby("form")} for o in ("before", "random", "after")}
    json.dump(out, open(sys.argv[4], "w"), indent=1, default=lambda z: z.item() if hasattr(z, "item") else z)
