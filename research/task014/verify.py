"""verify.py RUNDIR SET ANALYSIS.json: estimates and intervals rebuilt without the analysis code (week totals and influence functions)."""
import csv, json, sys
import numpy as np

D, S, R = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
week = {int(r["seed"]): int(r["week"]) for r in csv.DictReader(open(f"{D}/{S}_index.csv"))}
seeds = sorted(week); wk = np.array([week[s] for s in seeds]); n, G = len(seeds), len(set(wk)); x = {}
for r in csv.DictReader(open(f"{D}/{S}_episodes.csv")):
    x.setdefault((r["agent_order"], r["policy"]), {})[int(r["seed"])] = float(r["shortfall_bps"])
x = {k: np.array([v[s] for s in seeds]) for k, v in x.items()}


def st(z, w):
    s = np.sort(z)[::-1]; k = .05 * n; m = int(k); c = (s[:m].sum() + (k - m) * s[m]) / k; q = s[m]
    return (1 - w) * z.mean() + w * c, (1 - w) * (z - z.mean()) + w * (q + np.maximum(z - q, 0) / .05 - c)


N, bad = 0, []
for o, r in R["cells"].items():
    for pair, z in r["gain"].items():
        a, b = pair.split("-"); A = [p for oo, p in x if oo == o and p.startswith("dqn_s")] if a == "network_average" else [a]
        assert len(A) in (1, 5)
        for k, w in (("mean", 0.), ("cvar95", 1.), ("J_0.25", .25)):
            v = [st(x[o, p], w) for p in A]; y = st(x[o, b], w); d = np.mean([q[0] for q in v]) - y[0]
            i = np.mean([q[1] for q in v], 0) - y[1]; se = np.sqrt(G / (G - 1) * sum(i[wk == g].sum() ** 2 for g in set(wk))) / n
            for u, t, tol in ((d, z[k]["d"], 1e-6), (d - 1.96 * se, z[k]["ci95"][0], .4 * se + .06), (d + 1.96 * se, z[k]["ci95"][1], .4 * se + .06)):
                N += 1
                if abs(u - t) > tol: bad.append((o, pair, k, float(u), float(t)))
print(N, "numbers compared;", len(bad), "differ", *bad[:12], sep="\n")
