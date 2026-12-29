"""verify.py RUNDIR: rebuild the comparisons from step records without the analysis code. Path intervals by influence function, not bootstrap."""
import csv, json, sys
import numpy as np

D, bad, n = sys.argv[1], [], 0
R = json.load(open(f"{D}/analysis.json"))
for s in ("S0", "S1"):
    rows = list(csv.DictReader(open(f"{D}/{s}_episodes.csv")))
    a = np.fromfile(f"{D}/{s}_steps.f32", "<f4").reshape(len(rows), 50, 12).astype(float)
    cost = ((a[:, :, 4] + a[:, :, 6]).sum(1) / (50 * a[:, 0, 0]) - 1) * 1e4
    act = {(r["policy"], r["agent_order"], r["seed"]): float(r["shortfall_bps"]) for r in csv.DictReader(open(f"{D}/{s}_actions.csv"))}
    gap = max(abs(act[k] - float(r["shortfall_bps"])) for r in rows if (k := (r["policy"], r["agent_order"], r["seed"])) in act)
    g = {}
    for i, r in enumerate(rows):
        g.setdefault((r["agent_order"], r["policy"]), []).append((int(r["seed"]), i))
    ix = {k: [i for _, i in sorted(v)] for k, v in g.items()}
    ref = a[ix["after", "twap"]][:, :, 0]
    assert all(np.array_equal(a[i][:, :, 0], ref) for i in ix.values()), "oracle paths differ"
    print(s, "replay gap", gap, "oracle paths identical")
    for o in ("before", "random", "after"):
        x = {p: cost[i] for (oo, p), i in ix.items() if oo == o}
        for q, st in R[s][o]["average_minus_rule"].items():
            for k, w in (("mean", 0.), ("J_0.25", .25), ("cvar95", 1.)):
                def f(z):
                    v = np.sort(z)[-500]
                    c = np.sort(z)[-500:].mean()
                    return (1 - w) * z.mean() + w * c, (1 - w) * (z - z.mean()) + w * (v + np.maximum(z - v, 0) / .05 - c)
                runs = [f(x[p]) for p in sorted(x) if p.startswith("dqn_s")]
                b = f(x[q])
                d = np.array([r[0] - b[0] for r in runs])
                se = (np.mean([r[1] for r in runs], 0) - b[1]).std() / 100
                h = 2.7764451 * d.std(ddof=1) / 5 ** .5
                r = st[k]
                for name, u, v, tol in (("d", d.mean(), r["d"], 4e-3), ("t", d.mean() - h, r["t95"][0], 8e-3), ("lo", d.mean() - 1.96 * se, r["path_ci95"][0], .1 + .1 * se * 1.96), ("hi", d.mean() + 1.96 * se, r["path_ci95"][1], .1 + .1 * se * 1.96)):
                    n += 1
                    if abs(u - v) > tol:
                        bad.append((s, o, q, k, name, u, v))
print(n, "numbers compared;", len(bad), "differ", *bad[:15], sep="\n")
