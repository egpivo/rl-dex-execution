"""rules_vs.py RUNDIR OUT.json: paired path intervals of each rule (and the average network) minus TWAP and minus the published rule.
Added after the evaluation for the manuscript; same paths, bootstrap seed and count as analyze.py. Each interval is checked against an influence-function interval."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from analyze import D, RUNS, STAT, ci, cvar, t2


def infl(z, w):
    s = np.sort(z)
    v, c = s[-500], s[-500:].mean()
    return (1 - w) * (z - z.mean()) + w * (v + np.maximum(z - v, 0) / .05 - c)


def one(job):
    s, o = job
    ep = pd.read_csv(D / f"{s}_episodes.csv", usecols=["policy", "agent_order", "seed", "shortfall_bps"])
    x = {p: d.sort_values("seed").shortfall_bps.to_numpy() for p, d in ep[ep.agent_order == o].groupby("policy")}
    assert len(x) == 11 and all(len(v) == 10000 for v in x.values())
    bm, bv = t2.boot(x, 4000, 20261233)
    R, worst = {}, 0.
    for q in ("twap", "published"):
        for p in ("published", "t3_aware", "QI_mean", "QI_J", "average_network"):
            if p == q:
                continue
            ks, e = RUNS if p == "average_network" else [p], R.setdefault(f"{p}-{q}", {})
            for (k, f), w in zip(STAT.items(), (0., 1., .25)):
                d = float(np.mean([f(x[r].mean() - x[q].mean(), cvar(x[r]) - cvar(x[q])) for r in ks]))
                c = ci(np.mean([f(bm[r] - bm[q], bv[r] - bv[q]) for r in ks], 0))
                h = 1.96 * (np.mean([infl(x[r], w) for r in ks], 0) - infl(x[q], w)).std() / 100
                worst = max(worst, max(abs(c[0] - d + h), abs(c[1] - d - h)) / h)
                e[k] = {"d": d, "path_ci95": [float(c[0]), float(c[1])]}
    return s, o, R, worst


if __name__ == "__main__":
    out, worst = {}, 0.
    with ProcessPoolExecutor(6) as ex:
        for s, o, r, w in ex.map(one, [(s, o) for s in ("S0", "S1") for o in ("before", "random", "after")]):
            out.setdefault(s, {})[o] = r
            worst = max(worst, w)
    json.dump(out, open(sys.argv[2], "w"), indent=1)
    print("largest endpoint gap to the influence-function interval, in half-widths: %.3f" % worst)
    for s in out:
        for o in out[s]:
            for k, v in out[s][o].items():
                print(s, o, k, *("%s %+.1f [%+.1f, %+.1f]" % (m, z["d"], *z["path_ci95"]) for m, z in v.items()))
