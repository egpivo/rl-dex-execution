"""Read-only capability probe of the frozen baseline (no training, no new environment code).

Uses only development seeds 30000-30019, already visible and already replayed on 2026-11-06.
Needs .baseline/ from scripts/fetch_baseline.sh. Writes probe_results.json next to this file.
"""
import csv, hashlib, json, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / ".baseline"
sys.path.insert(0, str(BASE / "scripts/rl_equilibrium"))
import torch
from dqn_core import greedy_episode, load_q_network, normalize
from gym_env import AmmExecutionEnv

torch.set_num_threads(1)
DATA = BASE / "data/rl_equilibrium"
SEEDS = range(30_000, 30_020)
FT = {"completion_rule": "forced_terminal"}
FRACS = [(0, 0), (.1, 0), (0, .1), (.25, 0), (0, .25), (.5, 0), (0, .5), (.25, .25)]
# tag -> (mode, order) it was trained in
CKPTS = {
    "dynamic_duopoly": ("dynamic_duopoly", "before"), "order_random": ("dynamic_duopoly", "random"),
    "order_after": ("dynamic_duopoly", "after"), "constant_duopoly": ("constant_duopoly", "before"),
    "dynamic_monopoly": ("dynamic_monopoly", "before"), "completion_aware": ("dynamic_duopoly", "before"),
}


def rows(name):
    with (DATA / name).open(newline="") as f:
        return list(csv.DictReader(f))


def lookahead(raw, kappa=16.0, H=50, rho=0.02):
    """Port of LookaheadPolicy::act (execution_agent.rs), duopoly only; parity-tested below."""
    R, S = raw["remaining_inventory"], raw["oracle_price"]
    if R <= 1e-9:
        return 0
    n_left, best = max(H - raw["step"], 1), (0, float("inf"))
    for a, fr in enumerate(FRACS):
        cost, ok = 0.0, True
        for p, f in zip("ab", fr):
            if f == 0:
                continue
            q, y = R * f, raw[f"pool_{p}_inventory_y"]
            if q <= 0 or q >= y:
                ok = False
                break
            x = raw[f"pool_{p}_mid"] * y
            cost += x * q / (y - q) / (1 - raw[f"pool_{p}_fee_buy"]) - q * S + raw["gas_cost"]
        if not ok:
            continue
        pen = rho * S * R * (1 - sum(fr))
        total = cost + (pen if n_left <= 1 else kappa * pen / (n_left - 1))
        if total < best[1]:
            best = (a, total)
    return best[0]


def rollout(env, policy, seed, mode, order, prefix=(), force=None):
    """Full episode with recording. `prefix` replays given actions; `force` is one action after it."""
    obs, info = env.reset(seed=seed, mode=mode, agent_order=order, **FT)
    raw, done, rec, script = info["raw"], False, [], list(prefix) + ([force] if force is not None else [])
    while not done:
        a = script[len(rec)] if len(rec) < len(script) else policy(obs, raw)
        o, r = obs, raw
        obs, rew, done, _, info = env.step(a)
        raw = info["raw"]
        rec.append({"obs": o, "raw": r, "a": a, "r": rew})
    return rec, info["summary"]


def main():
    out, t0 = {"torch": torch.__version__, "python": sys.version.split()[0], "seeds": [30000, 30019]}, time.time()
    man = json.loads((DATA / "m3r_run_manifest.json").read_text())
    with AmmExecutionEnv(mode="dynamic_duopoly") as env:
        nets = {t: load_q_network(env, t) for t in CKPTS}
        out["checkpoints"] = {
            t: {"sha256_matches_manifest": hashlib.sha256((DATA / f"dqn_{t}.pt").read_bytes()).hexdigest()
                == man["checkpoints"][f"dqn_{t}.pt"],
                "params": sum(p.numel() for p in n.parameters())} for t, n in nets.items()}

        # committed values to compare with (development block)
        ref = {}
        for r in rows("m3r_priority.csv"):
            if r["train_order"] == r["test_order"]:
                ref[r["policy"][4:], int(r["seed"])] = float(r["shortfall_bps"])
        for r in rows("m3r_dynamic_fee_ablation.csv"):
            if r["train_mode"] == r["test_mode"]:
                ref[r["policy"][4:], int(r["seed"])] = float(r["shortfall_bps"])
        for r in rows("m3r_completion.csv"):
            if r["policy"] == "dqn_completion_aware" and r["completion_rule"] == "forced_terminal":
                ref["completion_aware", int(r["seed"])] = float(r["shortfall_bps"])

        # A. recording is passive; matches original evaluator and committed rows; identity; Q values
        res, n = {}, 0
        for t, (mode, order) in CKPTS.items():
            net = nets[t]

            def policy(obs, raw, net=net):
                with torch.inference_mode():
                    return int(net(normalize(obs)).argmax())

            same = match = 0
            ident = finer = rew = 0.0
            q0, ret, std = [], [], []
            for s in SEEDS:
                rec, summ = rollout(env, policy, s, mode, order)
                same += summ == greedy_episode(env, net, s, mode, agent_order=order, **FT)
                match += round(summ["shortfall_bps"], 4) == ref[t, s]
                parts = sum(summ[k] for k in ("drift_bps", "slippage_ex_fee_bps", "fee_paid_bps", "gas_paid_bps", "terminal_penalty_bps"))
                ident = max(ident, abs(parts - summ["shortfall_bps"]))
                rew = max(rew, abs(-1e4 * summ["total_reward"] - summ["shortfall_bps"]))
                # finer split of slippage-ex-fee from decision-time state only: quote basis + own impact
                acc = 0.0
                for x in rec:
                    r, fr = x["raw"], FRACS[x["a"]]
                    if mode == "dynamic_monopoly":
                        fr = (fr[0] + fr[1], 0)
                    legs, R = [fr], r["remaining_inventory"]
                    pools = {p: [r[f"pool_{p}_mid"] * r[f"pool_{p}_inventory_y"], r[f"pool_{p}_inventory_y"]] for p in "ab"}
                    if r["step"] == 49:
                        legs.append((1, 0) if mode == "dynamic_monopoly" else (.5, .5))
                    for leg in legs:
                        for p, f in zip("ab", leg):
                            q = R * f
                            if q <= 1e-12:
                                continue
                            X, Y = pools[p]
                            basis, impact = q * (X / Y - r["oracle_price"]), X * q / (Y - q) - q * X / Y
                            acc += basis + impact
                            pools[p] = [X + X * q / (Y - q), Y - q]
                        R -= R * sum(leg)
                finer = max(finer, abs(acc / 50_000 * 1e4 - summ["slippage_ex_fee_bps"]))
                with torch.inference_mode():
                    q0.append(-100 * float(net(normalize(rec[0]["obs"])).max()))
                ret.append(summ["shortfall_bps"])
                std.append(greedy_episode(env, net, s, mode, agent_order=order)["shortfall_bps"])  # training-time ending
                n += 3
            res[t] = {"mode": mode, "order": order, "recorded_equals_original_evaluator": f"{same}/20",
                      "matches_committed_csv_4dp": f"{match}/20", "max_identity_residual_bps": ident,
                      "max_reward_vs_shortfall_residual_bps": rew,
                      "max_basis_plus_impact_residual_bps_from_decision_state": finer,
                      "initial_q_implied_cost_bps": sum(q0) / 20, "mean_realized_shortfall_bps": sum(ret) / 20,
                      "mean_realized_standard_rule_bps": sum(std) / 20}
        out["inference"] = res

        # B. lookahead port parity against committed Rust rows
        la = {(r["agent_order"], int(r["seed"])): float(r["shortfall_bps"]) for r in rows("m3r_reference.csv")
              if r["policy"] == "lookahead" and r["mode"] == "dynamic_duopoly"}
        out["lookahead_port_matches_committed"] = {}
        for order in ("before", "random", "after"):
            m = sum(round(rollout(env, lambda o, r: lookahead(r), s, "dynamic_duopoly", order)[1]["shortfall_bps"], 4)
                    == la[order, s] for s in SEEDS)
            out["lookahead_port_matches_committed"][order] = f"{m}/20"
            n += 20

        # C. same-state counterfactual by prefix replay (feasibility only: 4 seeds x 3 times x 8 actions)
        net = nets["order_after"]

        def dqn(obs, raw):
            with torch.inference_mode():
                return int(net(normalize(obs)).argmax())

        same_state = same_oracle = total = greedy_best = 0
        gap = []
        for s in range(30_000, 30_004):
            base, bs = rollout(env, dqn, s, "dynamic_duopoly", "after")
            for t in (5, 20, 35):
                pre, vals = [x["a"] for x in base[:t]], []
                for a in range(8):
                    rec, summ = rollout(env, dqn, s, "dynamic_duopoly", "after", pre, a)
                    same_state += rec[t]["raw"] == base[t]["raw"]
                    same_oracle += all(x["raw"]["oracle_price"] == y["raw"]["oracle_price"] for x, y in zip(rec, base))
                    vals.append(summ["shortfall_bps"])
                    total += 1
                    n += 1
                greedy_best += vals.index(min(vals)) == base[t]["a"]
                gap.append(bs["shortfall_bps"] - min(vals))
            n += 1
        out["prefix_replay"] = {"branches": total, "branch_state_identical": same_state, "oracle_path_identical": same_oracle,
                                "states": len(gap), "greedy_action_was_hindsight_best": greedy_best}
    out["episodes"], out["seconds"] = n, round(time.time() - t0, 1)
    assert all(c["sha256_matches_manifest"] for c in out["checkpoints"].values())
    (HERE / "probe_results.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
