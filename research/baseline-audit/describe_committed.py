"""Post-hoc descriptive statistics from committed result CSVs (no simulation). Writes describe_results.json."""
import csv, json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
D = HERE.parents[1] / ".baseline/data/rl_equilibrium"
rows = lambda n: list(csv.DictReader((D / n).open(newline="")))
rng = np.random.default_rng(0)


def stats(v):
    v = np.sort(np.asarray(v))
    k = max(1, round(.05 * len(v)))
    return {"mean": v.mean(), "sd": v.std(ddof=1), "median": np.median(v), "p95": np.quantile(v, .95), "cvar95": v[-k:].mean(), "max": v[-1]}


def paired(d):
    d = np.asarray(d)
    b = d[rng.integers(0, len(d), (4000, len(d)))].mean(1)
    return {"mean": d.mean(), "ci95": [np.quantile(b, .025), np.quantile(b, .975)], "sd": d.std(ddof=1), "share_dqn_better": (d < 0).mean(), "worst_seed": d.max()}


def cvar_diff(a, b):
    a, b, k = np.asarray(a), np.asarray(b), round(.05 * len(a))
    i = rng.integers(0, len(a), (4000, len(a)))
    f = lambda x: np.sort(x, axis=-1)[..., -k:].mean(-1)
    bs = f(a[i]) - f(b[i])
    return {"diff": f(a) - f(b), "ci95": [np.quantile(bs, .025), np.quantile(bs, .975)]}


out = {"final_block": {}}
fin, ref = rows("m3r_final_paper_seeds.csv"), rows("m3r_reference_final.csv")
for o in ("before", "random", "after"):
    p = {"dqn": {int(r["seed"]): float(r["shortfall_bps"]) for r in fin if r["agent_order"] == o}}
    for r in ref:
        if r["agent_order"] == o:
            p.setdefault(r["policy"], {})[int(r["seed"])] = float(r["shortfall_bps"])
    S = sorted(p["dqn"])
    arr = {k: [v[s] for s in S] for k, v in p.items()}
    out["final_block"][o] = {"n": len(S), **{k: stats(v) for k, v in arr.items()},
        "dqn_minus_lookahead": paired(np.subtract(arr["dqn"], arr["lookahead"])), "dqn_minus_twap": paired(np.subtract(arr["dqn"], arr["twap"])),
        "cvar95_diff_vs_lookahead": cvar_diff(arr["dqn"], arr["lookahead"]), "cvar95_diff_vs_twap": cvar_diff(arr["dqn"], arr["twap"])}
    leg = {int(r["seed"]): float(r["forced_terminal_cost_bps"]) for r in fin if r["agent_order"] == o}
    leg = np.array([leg[s] for s in S])
    out["final_block"][o]["dqn_forced_leg_bps"] = {"all": leg.mean(), "worst_5pct": leg[np.argsort(arr["dqn"])[-50:]].mean()}

# decomposition on development seeds, agent-first, forced terminal
comp = [r for r in rows("m3r_completion.csv") if r["completion_rule"] == "forced_terminal" and r["seed_set"] == "test"]
parts = ["shortfall_bps", "drift_bps", "slippage_ex_fee_bps", "fee_bps", "gas_bps", "forced_terminal_cost_bps", "wait_share"]
out["dev_decomposition_forced"] = {p: {k: float(np.mean([float(r[k]) for r in comp if r["policy"] == p])) for k in parts} for p in sorted({r["policy"] for r in comp})}

# five framework-seed replicates
ts = [float(r["edge_mean"]) for r in rows("train_seed_stability/summary.csv")]
out["training_seeds"] = {"edges": ts, "mean": np.mean(ts), "sd_between": np.std(ts, ddof=1), "t95_halfwidth": 2.776 * np.std(ts, ddof=1) / 5 ** .5}

# the published agent-first checkpoint (framework seed 7) on the replicates' own evaluation block
la = {r["seed"]: float(r["shortfall_bps"]) for r in rows("m3r_reference.csv") if (r["policy"], r["mode"], r["agent_order"], r["seed_set"]) == ("lookahead", "dynamic_duopoly", "before", "test")}
pub = [float(r["shortfall_bps"]) - la[r["seed"]] for r in rows("m3r_priority.csv") if (r["train_order"], r["test_order"], r["seed_set"]) == ("before", "before", "test")]
out["training_seeds"]["published_checkpoint_edge"] = {"n": len(pub), "mean": float(np.mean(pub))}
tw = {(r["seed"], r["seed_set"], r["completion_rule"]): r["shortfall_bps"] for r in rows("m3r_completion.csv") if r["policy"] == "twap"}
fa = [r["shortfall_bps"] == tw[r["seed"], r["seed_set"], r["completion_rule"]] for r in rows("m3r_completion.csv") if r["policy"] == "fee_aware_twap"]
out["fee_aware_twap_same_cost_as_twap"] = f"{sum(fa)}/{len(fa)}"

# realised action mix by policy (development seeds)
act = [r for r in rows("m3_dqn_actions.csv") if r["mode"] == "DynamicDuopoly" and r["policy"] == "dqn"]
a = np.array([int(r["action"]) for r in act]); g = np.array([float(r["min_oracle_gap_bps"]) for r in act]); rem = np.array([float(r["remaining_frac"]) for r in act])
out["dqn_action_share"] = {str(i): float((a == i).mean()) for i in range(8)}
out["dqn_trade_share_by_gap"] = {n: {"n": int(m.sum()), "trade": float((a[m] != 0).mean())} for n, m in {
    "gap<-20": g < -20, "-20..-5": (g >= -20) & (g < -5), "-5..5": (g >= -5) & (g < 5), "5..20": (g >= 5) & (g < 20), ">=20": g >= 20}.items() if (m & (rem > 1e-6)).any()}
# what the paper calls TWAP: smallest clip >= 1/(steps left) out of {10,25,50}% of remaining
R, path = 1.0, []
for t in range(50):
    f = 1 / (50 - t); c = .1 if f <= .1 else .25 if f <= .25 else .5
    R *= 1 - c; path.append(R)
out["twap_as_implemented_remaining"] = {f"after_step_{k}": path[k - 1] for k in (5, 7, 10, 20, 25, 40, 50)}
(HERE / "describe_results.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
print(json.dumps(out, indent=1, default=lambda x: round(float(x), 3)))
