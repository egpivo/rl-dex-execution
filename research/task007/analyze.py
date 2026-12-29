"""analyze.py RUNDIR OUT.json. Rules: PROTOCOL.md."""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from tune import CELLS

_s = importlib.util.spec_from_file_location("t2", Path(__file__).resolve().parents[1] / "task002/analyze.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)
cvar, ci, RUNS, COMP = t2.cvar, t2.ci, t2.RUNS, t2.COMP
D, O, A = Path(sys.argv[1]), ["before", "random", "after"], "network_average"
STAT = {"mean": lambda m, c: m, "cvar95": lambda m, c: c, "J_0.25": lambda m, c: .75 * m + .25 * c}
KEY = {"mean": "mean", "J": "J_0.25"}


def load(cell):
    ep = pd.read_csv(D / f"{cell}_episodes.csv", usecols=["policy", "agent_order", "seed", "shortfall_bps", "terminal_penalty_bps", "completion_rate", "forced_qty_frac", *COMP])
    ac = pd.read_csv(D / f"{cell}_actions.csv", usecols=["policy", "agent_order", "seed", "shortfall_bps"])
    m = ac.merge(ep, on=["policy", "agent_order", "seed"], suffixes=("_b", ""))
    chk = {"reconciliation": float((ep.shortfall_bps - ep[COMP].sum(axis=1) - ep.terminal_penalty_bps).abs().max()), "min_completion": float(ep.completion_rate.min()), "replay_gap": float((m.shortfall_bps_b - m.shortfall_bps).abs().max()), "replayed": len(m)}
    return ep, chk


def one(job):
    cell, order = job
    ep, chk = load(cell)
    g = {p: d.sort_values("seed") for p, d in ep[ep.agent_order == order].groupby("policy")}
    x = {p: d.shortfall_bps.to_numpy() for p, d in g.items()}
    assert len({tuple(d.seed) for d in g.values()}) == 1 and all(len(v) == 10000 for v in x.values())
    bm, bv = t2.boot(x, 4000, 20261235)
    M, V = {p: v.mean() for p, v in x.items()}, {p: cvar(v) for p, v in x.items()}
    for T in (bm, bv, M, V):
        T[A] = np.mean([T[r] for r in RUNS], 0)
    dif = lambda p, q: {k: {"d": f(M[p] - M[q], V[p] - V[q]), "path_ci95": ci(f(bm[p] - bm[q], bv[p] - bv[q]))} for k, f in STAT.items()}
    R = {"policies": {p: {k: f(M[p], V[p]) for k, f in STAT.items()} for p in M}, "components": {p: {c: d[c].mean() for c in COMP} | {"forced_qty": d.forced_qty_frac.mean()} for p, d in g.items()}, "regret": {}, "network_minus": {}}
    for p in x:
        if p.startswith("dqn"):
            continue
        z = dif(A, p)
        for k, f in STAT.items():
            runs = [f(M[r] - M[p], V[r] - V[p]) for r in RUNS]
            t, c = t2.between(runs)["t95"], z[k]["path_ci95"]
            z[k] |= {"t95": t, "runs": runs, "reading": "rule" if min(c[0], t[0]) > 0 else "DQN" if max(c[1], t[1]) < 0 else "unresolved"}
        R["network_minus"][p] = z
    if cell in CELLS:
        for k in KEY:
            for m in ("fixed", "proportional", "intercept", "fullscaled", "full"):
                R["regret"][f"{m}_{k}"] = dif(f"{m}_{k}", f"retuned_{k}")[KEY[k]]
            for q in ("published", "twap", "full_untuned", A):
                R["regret"][f"{q}|{k}"] = dif(q, f"retuned_{k}")[KEY[k]]
            R["regret"][f"proportional-intercept|{k}"] = dif(f"proportional_{k}", f"intercept_{k}")[KEY[k]]
    else:
        for k in KEY:
            for q in ("published", "twap", "aware", f"full_{k}"):
                R["regret"][f"{q}-quadratic_{k}"] = dif(q, f"quadratic_{k}")
        R["_boot"] = {p: (bm[p], bv[p]) for p in x} | {A: (bm[A], bv[A])}
        R["_point"] = {p: (M[p], V[p]) for p in M}
    return cell, order, R, chk


if __name__ == "__main__":
    out = {"cells": {}, "checks": {}}
    with ProcessPoolExecutor(14) as ex:
        for c, o, r, k in ex.map(one, [(c, o) for c in [*CELLS, "S1", "S2"] for o in O]):
            out["cells"].setdefault(c, {})[o] = r
            out["checks"][c] = k
    out["mixture_change"] = {}
    for o in O:  # same bootstrap draws in S1 and S2, so episodes are paired by seed
        a, b = out["cells"]["S1"][o], out["cells"]["S2"][o]
        z = out["mixture_change"][o] = {"level": {}, "network_minus": {}}
        pa, pb, ba, bb = a.pop("_point"), b.pop("_point"), a.pop("_boot"), b.pop("_boot")
        for p in pa:
            z["level"][p] = {k: {"d": f(pb[p][0] - pa[p][0], pb[p][1] - pa[p][1]), "path_ci95": ci(f(bb[p][0] - ba[p][0], bb[p][1] - ba[p][1]))} for k, f in STAT.items()}
        for q in [p for p in pa if not p.startswith("dqn") and p != A]:
            h = lambda P, r: (P[r][0] - P[q][0], P[r][1] - P[q][1])
            z["network_minus"][q] = {k: {"d": f(*h(pb, A)) - f(*h(pa, A)), "path_ci95": ci(f(*h(bb, A)) - f(*h(ba, A))), "t95": t2.between([f(*h(pb, r)) - f(*h(pa, r)) for r in RUNS])["t95"]} for k, f in STAT.items()}
    s = json.load(open(D / "selection.json"))["selected"]
    out["chi_line"] = {}
    for k in KEY:
        for gas in ("fixed", "prop"):
            for o in O:
                c = [(q, s[n][o][f"retuned_{k}"]["chi"]) for n, (q, _) in CELLS.items() if n.startswith(gas) or q == 50]
                q, y = np.array(c).T
                b, i = np.polyfit(q * 10, y, 1)
                out["chi_line"][f"{k}|{gas}|{o}"] = {"slope_per_1e4Qy": b, "intercept": i, "chi": dict(zip((q / 10).tolist(), y)), "proportional_at_0.5pct": y[q == 50][0] / 10}
    json.dump(out, open(sys.argv[2], "w"), indent=1, default=lambda z: z.item() if hasattr(z, "item") else z)
