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
    x, n, bad, keep = {}, 0, [], {}
    for r in csv.DictReader(open(f"{D}/{c}_episodes.csv")):
        x.setdefault((r["agent_order"], r["policy"]), []).append((int(r["seed"]), float(r["shortfall_bps"])))
    x = {k: np.array([b for _, b in sorted(v)]) for k, v in x.items()}
    for o, r in R["cells"][c].items():
        for pair, z in r["gain"].items():
            a, b = pair.split("-")
            for k, w in W:
                (u, i), (v, j) = st(x[o, a], w), st(x[o, b], w)
                n += 3
                bad += check(u - v, i - j, z[k], (c, o, pair, k))
                if c in ("base", "const_30"):
                    keep[o, pair, k] = (u - v, i - j)
    return n, bad, c, keep


def check(d, inf, e, tag):
    h = 1.96 * inf.std() / 100
    return [(tag, u, v) for u, v, tol in ((d, e["d"], 1e-6), (d - h, e["path_ci95"][0], .1 * h + .06), (d + h, e["path_ci95"][1], .1 * h + .06)) if abs(u - v) > tol]


if __name__ == "__main__":
    with ProcessPoolExecutor(17) as ex:
        z = list(ex.map(cell, R["cells"]))
    n, bad, K = sum(q[0] for q in z), sum((q[1] for q in z), []), {q[2]: q[3] for q in z}
    for (o, pair, k), (d, i) in K["base"].items():
        e, j = K["const_30"][o, pair, k]
        n += 3
        bad += check(d - e, i - j, R["change_from_constant30_to_dynamic"][o][pair][k], ("change", o, pair, k))
    print(n, "numbers compared;", len(bad), "differ", *bad[:12], sep="\n")
