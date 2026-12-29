"""Is a validation block of n paths enough to pick a checkpoint on J? Usage: feasibility.py TASK002_EPISODES.csv OUT.json
Resamples Task 002 paths (already inspected) over the six networks of each ordering."""
import json, sys
import numpy as np
import pandas as pd

ep = pd.read_csv(sys.argv[1], usecols=["policy", "agent_order", "seed", "shortfall_bps"])
rng, REPS = np.random.default_rng(20261230), 2000
cv = lambda x: np.sort(x, axis=1)[:, -max(1, round(.05 * x.shape[1])):].mean(1)
out = {}
for o, d in ep[ep.policy.str.startswith("dqn")].groupby("agent_order"):
    x = d.pivot(index="seed", columns="policy", values="shortfall_bps")
    X = x.to_numpy()
    truth_m, truth_c = X.mean(0), cv(X.T)
    out[o] = {"networks": list(x.columns), "cvar95": truth_c.tolist(), "n": {}}
    for n in (50, 200, 500, 1000, 2000, 5000):
        M, C = np.empty((REPS, X.shape[1])), np.empty((REPS, X.shape[1]))
        for b in range(REPS):
            s = X[rng.integers(0, len(X), n)]
            M[b], C[b] = s.mean(0), cv(s.T)
        r = {"tail_paths": max(1, round(.05 * n)), "sd_mean": M.std(0).mean(), "sd_cvar95": C.std(0).mean()}
        for lam in (0, .25, .5, 1):
            J, T = (1 - lam) * M + lam * C, (1 - lam) * truth_m + lam * truth_c
            pick = J.argmin(1)
            r[f"lambda_{lam}"] = {"picks_best": float((pick == T.argmin()).mean()), "mean_regret_bps": float((T[pick] - T.min()).mean()),
                                  "random_pick_regret_bps": float((T - T.min()).mean()), "sd_paired_difference": float(np.mean([(J[:, i] - J[:, j]).std() for i in range(6) for j in range(i)]))}
        out[o]["n"][n] = r
json.dump(out, open(sys.argv[2], "w"), indent=1, default=float)
