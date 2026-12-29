"""Exploratory additions made after the main results were seen. Usage: supplement.py EPISODES.csv ANALYSIS.json OUT.json"""
import json, sys
import numpy as np
import pandas as pd

ep = pd.read_csv(sys.argv[1], usecols=lambda c: c != "actions")
an = json.load(open(sys.argv[2]))
RUNS = [p for p in an["before"]["policies"] if p.startswith("dqn_s")]
COMP = ["slippage_ex_fee_bps", "fee_bps", "gas_bps", "drift_bps"]
out = {"variance_share": {}, "forced_cost_by_size": {}, "cross_run": {}, "price_risk": {}}
K = 1e8 * .25 * 50 / 525600  # variance (bps^2) of a full order held to the end, times mean squared remaining share
for o, g in ep.groupby("agent_order"):
    V = out["variance_share"][o] = {}
    P = out["price_risk"][o] = {}
    for p, d in g.groupby("policy"):
        x = d.shortfall_bps.to_numpy()
        V[p] = {c: float(np.cov(d[c], x)[0, 1] / x.var(ddof=1)) for c in COMP}
        # Price moves act on inventory left AFTER each step's trades. analyze.py averages the share before each action;
        # shifting by one step replaces the initial 1 by the final 0, i.e. subtracts 1/50.
        msr = an[o]["inventory"][p]["mean_squared_remaining"] - 1 / 50
        P[p] = {"mean_squared_remaining_after_action": msr, "sd_implied_by_price_risk": float((K * msr) ** .5), "sd_drift": float(d.drift_bps.std()), "sd_shortfall": float(x.std(ddof=1))}
    r = g[g.policy.isin(RUNS)]
    B = out["forced_cost_by_size"][o] = {}
    for a, b in ((0, .01), (.01, .05), (.05, .1), (.1, .25), (.25, 1.01)):
        m = r[(r.forced_qty_frac >= a) & (r.forced_qty_frac < b)]
        q = m.forced_qty_frac.sum()
        cost = m.forced_slippage_bps.sum() + m.forced_fee_bps.sum() + m.forced_gas_bps.sum()
        B[f"{a}-{min(b, 1)}"] = {"share_of_paths": len(m) / len(r), "bps_of_forced_notional_vs_current_oracle": cost / q if len(m) else None,
                         "bps_of_forced_notional_vs_arrival": m.forced_total_bps.sum() / q if len(m) else None}
    c = lambda f: float(np.corrcoef([f(p) for p in RUNS], [an[o]["policies"][p]["cvar95"] for p in RUNS])[0, 1])
    out["cross_run"][o] = {"corr_cvar_with_forced_over_10pct": c(lambda p: an[o]["policies"][p]["forced_over_0.1"]), "corr_cvar_with_mean_squared_remaining": c(lambda p: P[p]["mean_squared_remaining_after_action"]),
                           "corr_cvar_with_sd": c(lambda p: an[o]["policies"][p]["sd"]), "corr_cvar_with_mean": c(lambda p: an[o]["policies"][p]["mean"])}
json.dump(out, open(sys.argv[3], "w"), indent=1)
for k in ("forced_cost_by_size", "cross_run"):
    print(k, json.dumps(out[k], default=float).replace("}, ", "},\n"))
for o in out["price_risk"]:
    print(o, {p: tuple(round(v, 2) for v in d.values()) for p, d in out["price_risk"][o].items()})
