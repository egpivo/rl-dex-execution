"""Independent checks of Task 002 numbers. Shares no code with analyze.py.
Usage: verify.py ACTIONS.csv EPISODES.csv STEPS.f32 ANALYSIS.json OUT.json"""
import json, sys
import numpy as np
import pandas as pd

act = pd.read_csv(sys.argv[1], dtype={"actions": str})
ep = pd.read_csv(sys.argv[2], dtype={"actions": str})
st = np.fromfile(sys.argv[3], "<f4").reshape(len(ep), 50, 12).astype(float)
an = json.load(open(sys.argv[4]))
out, N = {}, 50 * 1000.0
KEY = ["policy", "agent_order", "seed"]

# 1. two executions of every DQN episode: Python bridge rollout against Rust replay
m = act.merge(ep, on=KEY, suffixes=("_bridge", "_replay"))
out["bridge_vs_replay"] = {"episodes": len(m), "all_dqn_rows": int(ep.policy.str.startswith("dqn").sum()),
                           "max_abs_bps": float((m.shortfall_bps_bridge - m.shortfall_bps_replay).abs().max()), "same_actions": bool((m.actions_bridge == m.actions_replay).all())}
# 2. shortfall and each component rebuilt from step cash flows (f32, so about 1e-3 bps)
S, rem, q, cash, fee, gas, forced = st[..., 0], st[..., 1], st[..., 2] + st[..., 3], st[..., 4], st[..., 5], st[..., 6], st[..., 11]
bps = lambda x: x.sum(1) / N * 1e4
chk = {"shortfall_bps": bps(cash + gas - q * S[:, :1]), "slippage_ex_fee_bps": bps(cash - fee - q * S), "fee_bps": bps(fee), "gas_bps": bps(gas), "drift_bps": bps(q * (S - S[:, :1]))}
out["rebuilt_from_steps_max_abs_bps"] = {k: float(np.abs(v - ep[k]).max()) for k, v in chk.items()}
out["bought_minus_order_max_units"] = float(np.abs(q.sum(1) - 50).max())
# 3. inventory recursion and action fractions
frac = np.array([0, .1, .1, .25, .25, .5, .5, .5])
A = np.array([list(map(int, a)) for a in ep.actions])
R = 50 * np.concatenate([np.ones((len(ep), 1)), np.cumprod(1 - frac[A], 1)], 1)
out["inventory_from_actions_max_units"] = float(np.abs(R[:, :50] - rem).max())
out["forced_qty_from_actions_max_units"] = float(np.abs(R[:, 50] - 50 * ep.forced_qty_frac).max())
out["forced_only_last_step"] = bool(np.abs(forced[:, :49]).max() < 1e-9)
# 4. forced leg against an all-in bound: it is a subset of the last step's cost
last = (cash[:, -1] + gas[:, -1] - q[:, -1] * S[:, 0]) / N * 1e4
only = A[:, -1] == 0  # waited at the last step, so the last step IS the forced leg
out["forced_equals_last_step_when_waiting"] = {"episodes": int(only.sum()), "max_abs_bps": float(np.abs(last[only] - ep.forced_total_bps[only]).max()) if only.any() else None}
# 5. shocks shared across policies
idx = {k: g.sort_values("seed").index.to_numpy() for k, g in ep.groupby(["policy", "agent_order"])}
r0 = S[next(iter(idx.values()))]
out["oracle_paths_identical_across_cells"] = bool(all(np.array_equal(S[i], r0) for i in idx.values()))
# 6. reported statistics recomputed by a different route
bad, n = 0.0, 0
for (p, o), g in ep.groupby(["policy", "agent_order"]):
    x, r = sorted(g.shortfall_bps, reverse=True), an[o]["policies"][p]
    k = round(len(x) / 20)
    for a, b in ((sum(x) / len(x), r["mean"]), (sum(x[:k]) / k, r["cvar95"]), (sum(r["components"].values()), r["mean"])):
        bad, n = max(bad, abs(a - b)), n + 1
out["statistics_recomputed"] = {"n": n, "max_abs_bps": bad}
# 7. crossovers solved on the raw samples by bisection
worst, cnt = 0.0, 0
for o in ("before", "random", "after"):
    x = {p: np.sort(g.shortfall_bps.to_numpy())[::-1] for p, g in ep[ep.agent_order == o].groupby("policy")}
    J = lambda p, l: (1 - l) * x[p].mean() + l * x[p][:len(x[p]) // 20].mean()
    for p, d in an[o]["preference"]["pairs"].items():
        for b, c in d.items():
            if p == "dqn_replicate_average" or c["lambda"] is None:
                continue
            lo, hi = 0.0, 1.0
            f = lambda l: J(p, l) - J(b, l)
            for _ in range(60):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if f(lo) * f(mid) > 0 else (lo, mid)
            worst, cnt = max(worst, abs(lo - c["lambda"])), cnt + 1
out["crossovers_by_bisection"] = {"n": cnt, "max_abs": worst}
json.dump(out, open(sys.argv[5], "w"), indent=1)
print(json.dumps(out, indent=1))
