"""verify_primary.py RUNDIR SET ANALYSIS.json: what verify.py leaves out, namely the six corrected intervals and every mean difference without drift."""
import csv, json, sys
from statistics import NormalDist
import numpy as np

D, S, R = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3])); Z = NormalDist().inv_cdf(1 - .025 / 6)
week = {int(r["seed"]): int(r["week"]) for r in csv.DictReader(open(f"{D}/{S}_index.csv"))}
seeds = sorted(week); wk = np.array([week[s] for s in seeds]); wk = np.unique(wk, return_inverse=True)[1]; n, G = len(seeds), wk.max() + 1; x = {}
for r in csv.DictReader(open(f"{D}/{S}_episodes.csv")):
    x.setdefault((r["agent_order"], r["policy"]), {})[int(r["seed"])] = (float(r["shortfall_bps"]), float(r["drift_bps"]))
x = {k: np.array([v[s] for s in seeds]) for k, v in x.items()}
runs = [f"dqn_s{s}" for s in (11, 13, 17, 19, 23)]; count = {"primary": 0, "without drift": 0}; bad = []
for o, c in R["cells"].items():
    for pair, z in c["gain"].items():
        a, b = pair.split("-"); d = np.mean([x[o, p] for p in (runs if a == "network_average" else [a])], 0) - x[o, b]
        for kind, y, t, q in (("primary", d[:, 0], (z["mean"]["d"], z["mean"].get("ci_bonf6")), Z), ("without drift", d[:, 0] - d[:, 1], (z["mean_without_drift"]["d"], z["mean_without_drift"]["ci95"]), 1.96)):
            if t[1] is None: continue
            se = np.sqrt(G / (G - 1) * (np.bincount(wk, y - y.mean()) ** 2).sum()) / n
            for u, v, tol in ((y.mean(), t[0], 1e-6), (y.mean() - q * se, t[1][0], .4 * se + .06), (y.mean() + q * se, t[1][1], .4 * se + .06)):
                count[kind] += 1
                if abs(u - v) > tol: bad.append((o, pair, kind, float(u), float(v)))
assert count["primary"] == 18
print(count, "numbers compared;", len(bad), "differ", *bad[:12], sep="\n")
