"""verify.py RUNDIR ANALYSIS.json: estimates and both intervals rebuilt without the analysis code (influence functions, not bootstrap)."""
import csv, json, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

D, R = sys.argv[1], json.load(open(sys.argv[2]))
W = (("mean", 0.), ("cvar95", 1.), ("J_0.25", .25))
SEEDS = ("11", "13", "17", "19", "23")


def members(g):
    if g == "original":
        return ["dqn_s" + s for s in SEEDS]
    a, _, k = g.partition("_")
    return [f"{a}_s{s}" + (f"_{k}" if k else "") for s in SEEDS] if a in ("split", "sizes") else [g]


def st(z, w):
    s = np.sort(z)[-500:]
    return (1 - w) * z.mean() + w * s.mean(), (1 - w) * (z - z.mean()) + w * (s[0] + np.maximum(z - s[0], 0) / .05 - s.mean())


def cell(o):
    x, n, bad = {}, 0, []
    for r in csv.DictReader(open(f"{D}/episodes_{o}.csv")):
        assert r["agent_order"] == o
        x.setdefault(r["policy"], []).append((int(r["seed"]), float(r["shortfall_bps"])))
    x = {k: np.array([b for _, b in sorted(v)]) for k, v in x.items()}
    q = {(p, k): st(v, w) for p, v in x.items() for k, w in W}
    for pair, z in R["cells"][o]["d"].items():
        a, b = (members(g) for g in pair.split("-"))
        for k, _ in W:
            A, B = [q[p, k] for p in a], [q[p, k] for p in b]
            va, vb = np.array([v[0] for v in A]), np.array([v[0] for v in B])
            d = va.mean() - vb.mean()
            h = 1.96 * (np.mean([v[1] for v in A], 0) - np.mean([v[1] for v in B], 0)).std() / 100
            sa, sb = va.var(ddof=1) / 5, vb.var(ddof=1) / 5 if len(b) == 5 else 0.
            df = (sa + sb) ** 2 / ((sa * sa + sb * sb) / 4)
            # t quantile by Simpson integration of the density
            u = np.linspace(0, 40, 400001); f = (1 + u * u / df) ** (-(df + 1) / 2); c = np.cumsum((f[1:] + f[:-1]) / 2); tq = u[np.searchsorted(c / c[-1], .95)] if df > 3.9 else None
            e = z[k]
            chk = [(d, e["d"], 1e-6), (d - h, e["path_ci95"][0], .1 * h + .06), (d + h, e["path_ci95"][1], .1 * h + .06)]
            if tq:
                t = tq * (sa + sb) ** .5
                chk += [(d - t, e["run_ci95"][0], .002 * t + 1e-3), (d + t, e["run_ci95"][1], .002 * t + 1e-3)]
            n += len(chk)
            bad += [((o, pair, k), y, t) for y, t, tol in chk if abs(y - t) > tol]
    return n, bad


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex:
        z = list(ex.map(cell, R["cells"]))
    bad = sum((b for _, b in z), [])
    print(sum(n for n, _ in z), "numbers compared;", len(bad), "differ", *bad[:12], sep="\n")
