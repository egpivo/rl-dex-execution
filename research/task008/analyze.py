"""analyze.py RUNDIR OUT.json. Rules: PROTOCOL.md."""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pandas as pd
from tune import CELLS, O

_s = importlib.util.spec_from_file_location("t2", Path(__file__).resolve().parents[1] / "task002/analyze.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)
cvar, ci, COMP = t2.cvar, t2.ci, t2.COMP
D = Path(sys.argv[1])
STAT = {"mean": lambda m, c: m, "cvar95": lambda m, c: c, "J_0.25": lambda m, c: .75 * m + .25 * c}
# (competitor, quadratic rule); gain = competitor - quadratic
PAIRS = [(f"{a}_{k}", f"{b}_{k}") for k in ("mean", "J") for a, b in (("lin", "quad"), ("linre", "quadre"), ("quad", "quadre"))] + [(q, f"{r}_{k}") for k in ("mean", "J") for q in ("published", "twap") for r in ("quad", "quadre")]


def one(job):
    cell, order = job
    ep = pd.read_csv(D / f"{cell}_episodes.csv", usecols=["policy", "agent_order", "seed", "shortfall_bps", "terminal_penalty_bps", "completion_rate", "forced_qty_frac", *COMP])
    ep = ep[ep.agent_order == order]
    chk = {"reconciliation": float((ep.shortfall_bps - ep[COMP].sum(axis=1) - ep.terminal_penalty_bps).abs().max()), "min_completion": float(ep.completion_rate.min()), "rows": len(ep)}
    g = {p: d.sort_values("seed") for p, d in ep.groupby("policy")}
    x = {p: d.shortfall_bps.to_numpy() for p, d in g.items()}
    assert len(x) == 10 and all((d.seed.to_numpy() == range(650000, 660000)).all() for d in g.values())
    bm, bv = t2.boot(x, 4000, 20261236)
    P = {p: (v.mean(), cvar(v)) for p, v in x.items()}
    R = {"policies": {p: {k: f(*P[p]) for k, f in STAT.items()} | {c: d[c].mean() for c in COMP} | {"forced_qty": d.forced_qty_frac.mean()} for p, d in g.items()}, "gain": {}}
    B = {}
    for a, b in PAIRS:
        z = R["gain"][f"{a}-{b}"] = {}
        for k, f in STAT.items():
            B[a, b, k] = f(bm[a], bv[a]) - f(bm[b], bv[b])
            c = ci(B[a, b, k])
            z[k] = {"d": f(*P[a]) - f(*P[b]), "path_ci95": c, "reading": "holds" if c[0] > 0 else "reversed" if c[1] < 0 else "unresolved"}
    return cell, order, R, chk, B


if __name__ == "__main__":
    out, boots = {"cells": {}, "checks": {}, "change_from_constant30_to_dynamic": {}}, {}
    with ProcessPoolExecutor(17) as ex:
        for c, o, r, k, b in ex.map(one, [(c, o) for c in CELLS for o in O]):
            out["cells"].setdefault(c, {})[o] = r
            out["checks"][f"{c}|{o}"] = k
            if c in ("base", "const_30"):
                boots[c, o] = b
    for o in O:  # same shocks and same bootstrap draws in both markets
        out["change_from_constant30_to_dynamic"][o] = {f"{a}-{b}": {k: {"d": out["cells"]["base"][o]["gain"][f"{a}-{b}"][k]["d"] - out["cells"]["const_30"][o]["gain"][f"{a}-{b}"][k]["d"], "path_ci95": ci(boots["base", o][a, b, k] - boots["const_30", o][a, b, k])} for k in STAT} for a, b in PAIRS}
    json.dump(out, open(sys.argv[2], "w"), indent=1, default=lambda z: z.item() if hasattr(z, "item") else z)
