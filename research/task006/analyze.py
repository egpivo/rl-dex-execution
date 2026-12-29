"""analyze.py RUNDIR OUT.json. Rules: PROTOCOL.md."""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd

_s = importlib.util.spec_from_file_location("t2", Path(__file__).resolve().parents[1] / "task002/analyze.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)
cvar, ci, RUNS, COMP = t2.cvar, t2.ci, t2.RUNS, t2.COMP
D, RULES = Path(sys.argv[1]), ["QI_mean", "QI_J", "t3_aware", "published", "twap"]
STAT = {"mean": lambda m, c: m, "cvar95": lambda m, c: c, "J_0.25": lambda m, c: .75 * m + .25 * c}


def one(job):
    s, o = job
    ep = pd.read_csv(D / f"{s}_episodes.csv", dtype={"actions": str})
    st = np.memmap(D / f"{s}_steps.f32", "<f4", "r").reshape(len(ep), 50, 12)
    g = {p: d.sort_values("seed") for p, d in ep[ep.agent_order == o].groupby("policy")}
    assert len(g) == 11 and all((d.seed.to_numpy() == np.arange(560000, 570000)).all() for d in g.values())
    x = {p: d.shortfall_bps.to_numpy() for p, d in g.items()}
    bm, bv = t2.boot(x, 4000, 20261233)
    R = {"policies": {}, "average_minus_rule": {}}
    for p, d in g.items():
        a = np.asarray(st[d.index.to_numpy()], float)
        left = ((a[:, :, 1] - a[:, :, 2] - a[:, :, 3]) / 50).clip(0)
        R["policies"][p] = {"mean": x[p].mean(), "sd": x[p].std(ddof=1), "cvar95": cvar(x[p]), "J_0.25": .75 * x[p].mean() + .25 * cvar(x[p]), "exposure_m": (left ** 2).mean(), "forced_qty": d.forced_qty_frac.mean(),
                            "forced_cost": d.forced_total_bps.mean(), "components": {c: d[c].mean() for c in COMP}}
    P = R["policies"]
    for q in RULES:
        R["average_minus_rule"][q] = {}
        for k, f in STAT.items():
            run = [f(x[r].mean() - x[q].mean(), cvar(x[r]) - cvar(x[q])) for r in RUNS]
            b, path = t2.between(run), ci(np.mean([f(bm[r] - bm[q], bv[r] - bv[q]) for r in RUNS], 0))
            R["average_minus_rule"][q][k] = {"d": b["mean"], "path_ci95": path, "t95": b["t95"], "runs": run, "original": P["dqn_original"][k] - P[q][k],
                                             "reading": "rule" if min(path[0], b["t95"][0]) > 0 else "DQN" if max(path[1], b["t95"][1]) < 0 else "unresolved"}
        R["average_minus_rule"][q]["components"] = {c: np.mean([P[r]["components"][c] for r in RUNS]) - P[q]["components"][c] for c in COMP}
    return R


if __name__ == "__main__":
    jobs = [(s, o) for s in ("S0", "S1") for o in ("before", "random", "after")]
    with ProcessPoolExecutor(6) as ex:
        r = list(ex.map(one, jobs))
    out = {}
    for (s, o), v in zip(jobs, r):
        out.setdefault(s, {})[o] = v
    json.dump(out, open(sys.argv[2], "w"), indent=1, default=lambda z: z.item() if hasattr(z, "item") else z)
