"""verify.py RUNDIR ANALYSIS.json: estimates and path intervals rebuilt without the analysis code (influence functions, not bootstrap)."""
import csv, json, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

D, R = sys.argv[1], json.load(open(sys.argv[2]))
W = (("mean", 0.), ("cvar95", 1.), ("J_0.25", .25))


def st(z, w):
    s = np.sort(z)[-500:]
    return (1 - w) * z.mean() + w * s.mean(), (1 - w) * (z - z.mean()) + w * (s[0] + np.maximum(z - s[0], 0) / .05 - s.mean())


def cell(c):
    x, n, bad = {}, 0, []
    for r in csv.DictReader(open(f"{D}/{c}_episodes.csv")):
        x.setdefault((r["agent_order"], r["policy"]), []).append((int(r["seed"]), float(r["shortfall_bps"])))
    x = {k: np.array([b for _, b in sorted(v)]) for k, v in x.items()}
    for o, r in R["cells"][c].items():
        for pair, z in r["gain"].items():
            a, b = pair.split("-")
            A = [p for oo, p in x if oo == o and p.startswith("dqn_s")] if a == "network_average" else [a]
            assert len(A) in (1, 5)
            for k, w in W:
                s, (v, j) = [st(x[o, p], w) for p in A], st(x[o, b], w)
                d, h = np.mean([q[0] for q in s]) - v, 1.96 * (np.mean([q[1] for q in s], 0) - j).std() / 100
                n += 3
                e = z[k]
                bad += [((c, o, pair, k), u, t) for u, t, tol in ((d, e["d"], 1e-6), (d - h, e["path_ci95"][0], .1 * h + .06), (d + h, e["path_ci95"][1], .1 * h + .06)) if abs(u - t) > tol]
    return n, bad


if __name__ == "__main__":
    with ProcessPoolExecutor(12) as ex:
        z = list(ex.map(cell, R["cells"]))
    bad = sum((b for _, b in z), [])
    print(sum(n for n, _ in z), "numbers compared;", len(bad), "differ", *bad[:12], sep="\n")
