"""analyze.py RUNDIR OUT.json. Rules: PROTOCOL.md."""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd

H = Path(__file__).resolve().parents[1]


def mod(name, p):
    s = importlib.util.spec_from_file_location(name, H / p)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


t2, t8 = mod("t2", "task002/analyze.py"), mod("t8tune", "task008/tune.py")
cvar, ci, COMP, RUNS, CELLS, O = t2.cvar, t2.ci, t2.COMP, t2.RUNS, t8.CELLS, t8.O
D, NET = Path(sys.argv[1]), "network_average"
STAT = {"mean": lambda m, c: m, "cvar95": lambda m, c: c, "J_0.25": lambda m, c: .75 * m + .25 * c}
# gain = first - second; positive favours the second
PAIRS = [(f"{a}{t}_{k}", f"{b}{t}_{k}") for k in ("mean", "J") for t in ("", "re") for a, b in (("lin", "quad"), ("same", "quad"), ("free", "quad"), ("free", "fquad"), ("flin", "fquad"), ("quad", "fquad"), ("same", "free"))]
PAIRS += [("twap", f"{r}_{k}") for k in ("mean", "J") for r in ("quad", "quadre", "free", "fquad")] + [(f"{r}_{k}", f"{r}re_{k}") for r in ("free", "fquad") for k in ("mean", "J")]
NETPAIRS = [(NET, f"{r}_{k}") for k in ("mean", "J") for r in ("quad", "same", "free", "flin", "fquad")] + [(NET, "published")]


def one(job):
    cell, order = job
    ep = pd.read_csv(D / f"{cell}_episodes.csv", usecols=["policy", "agent_order", "seed", "shortfall_bps", "terminal_penalty_bps", "completion_rate", "forced_qty_frac", "actions", *COMP])
    ep = ep[ep.agent_order == order]
    chk = {"reconciliation": float((ep.shortfall_bps - ep[COMP].sum(axis=1) - ep.terminal_penalty_bps).abs().max()), "min_completion": float(ep.completion_rate.min()), "rows": len(ep)}
    if cell == "base":
        ac = pd.read_csv(D / "base_actions.csv", usecols=["policy", "agent_order", "seed", "shortfall_bps"]).merge(ep, on=["policy", "agent_order", "seed"], suffixes=("_b", ""))
        chk |= {"replay_gap": float((ac.shortfall_bps_b - ac.shortfall_bps).abs().max()), "replayed": len(ac)}
    g = {p: d.sort_values("seed") for p, d in ep.groupby("policy")}
    x = {p: d.shortfall_bps.to_numpy() for p, d in g.items()}
    assert len(x) == 26 + 6 * (cell == "base") and all((d.seed.to_numpy() == range(660000, 670000)).all() for d in g.values())
    bm, bv = t2.boot(x, 4000, 20261237)
    P = {p: (v.mean(), cvar(v)) for p, v in x.items()}
    R = {"policies": {p: {k: f(*P[p]) for k, f in STAT.items()} | {c: d[c].mean() for c in COMP} | {"forced_qty": d.forced_qty_frac.mean(), "steps_traded": 50 - d.actions.str.count("0").mean()} for p, d in g.items()}, "gain": {}}
    pairs = PAIRS
    if cell == "base":
        P[NET], bm[NET], bv[NET] = tuple(np.mean([P[r] for r in RUNS], 0)), np.mean([bm[r] for r in RUNS], 0), np.mean([bv[r] for r in RUNS], 0)
        R["policies"][NET] = {k: float(np.mean([R["policies"][r][k] for r in RUNS])) for k in R["policies"][RUNS[0]]}
        pairs = PAIRS + NETPAIRS
    for a, b in pairs:
        z = R["gain"][f"{a}-{b}"] = {}
        for k, f in STAT.items():
            c = ci(f(bm[a], bv[a]) - f(bm[b], bv[b]))
            z[k] = {"d": f(*P[a]) - f(*P[b]), "path_ci95": c}
            lo, hi = c
            if a == NET:
                z[k]["runs"] = [f(*P[r]) - f(*P[b]) for r in RUNS]
                z[k]["t95"] = t = t2.between(z[k]["runs"])["t95"]
                lo, hi = min(lo, t[0]), max(hi, t[1])
            z[k]["reading"] = "holds" if lo > 0 else "reversed" if hi < 0 else "unresolved"
    return cell, order, R, chk


if __name__ == "__main__":
    out = {"cells": {}, "checks": {}}
    with ProcessPoolExecutor(12) as ex:
        for c, o, r, k in ex.map(one, [(c, o) for c in CELLS for o in O]):
            out["cells"].setdefault(c, {})[o] = r
            out["checks"][f"{c}|{o}"] = k
    json.dump(out, open(sys.argv[2], "w"), indent=1, default=lambda z: z.item() if hasattr(z, "item") else z)
