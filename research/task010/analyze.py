"""analyze.py RUNDIR OUT.json. d = networks minus the other policy; negative favours the networks. Rules: PROTOCOL.md."""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd

_s = importlib.util.spec_from_file_location("t2", Path(__file__).resolve().parents[1] / "task002/analyze.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)
D, S, COMP = Path(sys.argv[1]), (11, 13, 17, 19, 23), t2.COMP
GROUPS = {"original": [f"dqn_s{s}" for s in S], **{f"{a}{x}": [f"{a}_s{s}{x}" for s in S] for a in ("split", "sizes") for x in ("", "_mean", "_J")}}
STAT = {"mean": lambda m, c: m, "cvar95": lambda m, c: c, "J_0.25": lambda m, c: .75 * m + .25 * c}
RULES = [f"{r}_{k}" for k in ("mean", "J") for r in ("quad", "lin", "same", "free", "fquad", "flin", "quadAS", "linAS", "quadAZ", "linAZ")]
GP = [("split", "original"), ("sizes", "original"), ("sizes", "split")] + [(f"{a}_{k}", b) for a in ("split", "sizes") for k in ("mean", "J") for b in (a, "original")]


def tq(df, u=np.linspace(0, 400, 2000001)):
    """97.5% t quantile by integrating the density (no scipy on the compute host)"""
    c = np.cumsum((1 + u * u / df) ** (-(df + 1) / 2))
    return float(u[np.searchsorted(c / c[-1], .95)])


def welch(a, b):
    a, b = np.array(a), np.array(b)
    u, v = a.var(ddof=1) / 5, b.var(ddof=1) / 5
    h = tq((u + v) ** 2 / ((u * u + v * v) / 4)) * (u + v) ** .5
    return [a.mean() - b.mean() - h, a.mean() - b.mean() + h]


def one(order):
    ep = pd.read_csv(D / f"episodes_{order}.csv", dtype={"actions": str})
    ac = pd.read_csv(D / f"actions_{order}.csv", usecols=["policy", "seed", "shortfall_bps"]).merge(ep, on=["policy", "seed"], suffixes=("_b", ""))
    g = {p: d.sort_values("seed") for p, d in ep.groupby("policy")}
    assert all((d.seed.to_numpy() == range(670000, 680000)).all() for d in g.values()) and set(sum(GROUPS.values(), []) + RULES) <= set(g)
    chk = {"replay_gap": float((ac.shortfall_bps_b - ac.shortfall_bps).abs().max()), "replayed": len(ac), "min_completion": float(ep.completion_rate.min()),
           "reconciliation": float((ep.shortfall_bps - ep[COMP].sum(axis=1) - ep.terminal_penalty_bps).abs().max()), "policies": len(g)}
    x = {p: d.shortfall_bps.to_numpy() for p, d in g.items()}
    bm, bv = t2.boot(x, 4000, 20261238)
    P = {p: (v.mean(), t2.cvar(v)) for p, v in x.items()}
    R = {"policies": {p: {k: f(*P[p]) for k, f in STAT.items()} | {c: d[c].mean() for c in COMP} | {"forced_qty": d.forced_qty_frac.mean(), "steps_traded": 50 - d.actions.str.count("0").mean()} for p, d in g.items()}, "groups": {}, "d": {}}
    for n, rs in GROUPS.items():
        R["groups"][n] = {k: float(np.mean([R["policies"][r][k] for r in rs])) for k in R["policies"][rs[0]]} | {f"sd_{k}": float(np.std([R["policies"][r][k] for r in rs], ddof=1)) for k in STAT}
    B = lambda n, f: np.mean([f(bm[r], bv[r]) for r in GROUPS.get(n, [n])], 0)
    V = lambda n, f: [float(f(*P[r])) for r in GROUPS.get(n, [n])]
    for a, b in [(a, b) for a in GROUPS for b in RULES] + GP:
        z = R["d"][f"{a}-{b}"] = {}
        for k, f in STAT.items():
            va, vb = V(a, f), V(b, f)
            pc = t2.ci(B(a, f) - B(b, f))
            rc = welch(va, vb) if b in GROUPS else t2.between(np.array(va) - vb[0])["t95"]
            lo, hi = min(pc[0], rc[0]), max(pc[1], rc[1])
            z[k] = {"d": np.mean(va) - np.mean(vb), "path_ci95": pc, "run_ci95": rc, "reading": "worse" if lo > 0 else "better" if hi < 0 else "unresolved"}
    return order, R, chk


if __name__ == "__main__":
    out = {"cells": {}, "checks": {}}
    with ProcessPoolExecutor(3) as ex:
        for o, r, c in ex.map(one, t2.ORDERS):
            out["cells"][o], out["checks"][o] = r, c
    json.dump(out, open(sys.argv[2], "w"), indent=1, default=lambda z: z.item() if hasattr(z, "item") else z)
