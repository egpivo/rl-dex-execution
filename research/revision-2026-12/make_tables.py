"""Numbers for the revised manuscript tables, read from committed result CSVs. No simulation, no training.
Needs .baseline/ (scripts/fetch_baseline.sh). Writes tables.json next to this file."""
import csv, json
from collections import defaultdict
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
D = HERE.parents[1] / ".baseline/data/rl_equilibrium"
rows = lambda n: list(csv.DictReader((D / n).open(newline="")))
B = 4000


def by_seed(rs, key, col="shortfall_bps"):
    out = defaultdict(dict)
    for r in rs:
        out[key(r)][int(r["seed"])] = float(r[col])
    return out


def paired(a, b):
    s = sorted(a)
    assert s == sorted(b), "seed sets differ"
    d = np.array([a[i] - b[i] for i in s])
    rng = np.random.default_rng(0)
    m = d[rng.integers(0, len(d), (B, len(d)))].mean(1)
    return {"n": len(d), "diff": d.mean(), "ci95": list(np.quantile(m, [.025, .975]))}


out = {}
# full agent-first ladder on the final block, forced completion
lad = by_seed(rows("final_ladder.csv"), lambda r: r["policy"])
lad["dqn"] = by_seed([r for r in rows("m3r_final_paper_seeds.csv") if r["agent_order"] == "before"], lambda r: "d")["d"]
lad["stochastic_rollout"] = by_seed([r for r in rows("m3r_stochastic_planner_final.csv") if r["policy"] == "stochastic_planner"], lambda r: 0)[0]
out["ladder_final"] = {p: {"mean": np.mean(list(v.values())), **paired(v, lad["lookahead"])} for p, v in lad.items()}

# schedule and myopic rungs exist only on development seeds, standard completion rule
m1 = [r for r in rows("m1_results.csv") if r["mode"] == "DynamicDuopoly"]
dev, comp = by_seed(m1, lambda r: r["policy"]), by_seed(m1, lambda r: r["policy"], "completion_rate")
dq = [r for r in rows("m3_dqn_results.csv") if r["mode"] == "DynamicDuopoly" and r["seed_set"] == "test"]
dev["dqn"], comp["dqn"] = by_seed(dq, lambda r: 0)[0], by_seed(dq, lambda r: 0, "completion_rate")[0]
out["ladder_dev_standard"] = {p: {"mean": np.mean(list(v.values())), "completion": np.mean(list(comp[p].values())), **paired(v, dev["lookahead"])} for p, v in dev.items()}

# where the edge comes from, headline completion rule, development seeds, agent-first
c = [r for r in rows("m3r_completion.csv") if r["completion_rule"] == "forced_terminal" and r["seed_set"] == "test"]
out["decomposition"] = {}
for k in ("shortfall_bps", "slippage_ex_fee_bps", "fee_bps", "gas_bps", "drift_bps"):
    v = by_seed(c, lambda r: r["policy"], k)
    out["decomposition"][k] = {"dqn": np.mean(list(v["dqn_unconstrained"].values())), "lookahead": np.mean(list(v["lookahead"].values())),
                               "twap": np.mean(list(v["twap"].values())), **paired(v["dqn_unconstrained"], v["lookahead"])}

ab = rows("m3r_dynamic_fee_ablation.csv")
g = by_seed([r for r in ab if r["seed_set"] == "test"], lambda r: (r["train_mode"], r["test_mode"]))
la = by_seed([r for r in rows("m3r_reference.csv") if r["policy"] == "lookahead" and r["agent_order"] == "before" and r["seed_set"] == "test"], lambda r: r["mode"])
out["ablation"] = {f"{a}->{b}": {"mean": np.mean(list(v.values())), **paired(v, la[b])} for (a, b), v in g.items() if b in la}

(HERE / "tables.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
print(json.dumps(out, default=lambda x: round(float(x), 3)).replace("}, ", "},\n"))
