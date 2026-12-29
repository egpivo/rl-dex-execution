"""verify.py RUNDIR ANALYSIS.json: point estimates and path intervals rebuilt without the analysis code (influence functions, not bootstrap)."""
import csv, json, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

D, R = sys.argv[1], json.load(open(sys.argv[2]))


def st(z, w):
    s = np.sort(z)[-500:]
    return (1 - w) * z.mean() + w * s.mean(), (1 - w) * (z - z.mean()) + w * (s[0] + np.maximum(z - s[0], 0) / .05 - s.mean())


def cell(c):
    x, n, bad = {}, 0, []
    for r in csv.DictReader(open(f"{D}/{c}_episodes.csv")):
        x.setdefault((r["agent_order"], r["policy"]), []).append((int(r["seed"]), float(r["shortfall_bps"])))
    x = {k: np.array([b for _, b in sorted(v)]) for k, v in x.items()}
    for o, r in R["cells"][c].items():
        nets = sorted(p for oo, p in x if oo == o and p.startswith("dqn_s"))
        assert len(nets) == 5
        def cmp(ps, q, w, e, tag):
            nonlocal n
            a, b = [st(x[o, p], w) for p in ps], st(x[o, q], w)
            d, h = np.mean([v[0] for v in a]) - b[0], 1.96 * (np.mean([v[1] for v in a], 0) - b[1]).std() / 100
            for u, v, tol in ((d, e["d"], 1e-6), (d - h, e["path_ci95"][0], .1 * h + .06), (d + h, e["path_ci95"][1], .1 * h + .06)):
                n += 1
                if abs(u - v) > tol:
                    bad.append((c, o, tag, u, v))
        for q, z in r["network_minus"].items():
            for k, w in (("mean", 0.), ("cvar95", 1.), ("J_0.25", .25)):
                cmp(nets, q, w, z[k], q + k)
        for m, e in r["regret"].items():
            if "|" in m or c in ("S1", "S2"):
                continue
            k = m.rsplit("_", 1)[1]
            cmp([m], f"retuned_{k}", .25 if k == "J" else 0., e, m)
    return n, bad


if __name__ == "__main__":
    with ProcessPoolExecutor(11) as ex:
        z = list(ex.map(cell, R["cells"]))
    bad = sum((b for _, b in z), [])
    print(sum(n for n, _ in z), "numbers compared;", len(bad), "differ", *bad[:12], sep="\n")
