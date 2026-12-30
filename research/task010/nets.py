"""nets.py score RUNDIR | eval RUNDIR. Greedy rollouts of the Task 010 networks (rules: PROTOCOL.md)."""
import csv, hashlib, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/rl_equilibrium"), str(ROOT / "research/task002")]
DATA = ROOT / "data/rl_equilibrium"
SETS, ORDERS, SEEDS = ("split", "sizes"), ("before", "random", "after"), (11, 13, 17, 19, 23)
RUNS = [(a, o, s) for a in SETS for o in ORDERS for s in SEEDS]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rollout(job):
    aset, order, path, base, n = job
    os.environ["RL_ACTION_SET"] = aset
    import torch
    from dqn_core import QNet, greedy_action
    from gym_env import AmmExecutionEnv
    torch.set_num_threads(1)
    out = []
    with AmmExecutionEnv(mode="dynamic_duopoly") as env:
        net = QNet(env.obs_dim, env.n_actions)
        net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        net.eval()
        for seed in range(base, base + n):
            obs, _ = env.reset(seed=seed, mode="dynamic_duopoly", agent_order=order, completion_rule="forced_terminal")
            acts, done = "", False
            while not done:
                a = greedy_action(net, obs)
                acts += chr(48 + a)
                obs, _, done, _, info = env.step(a)
            out.append((seed, acts, info["summary"]["shortfall_bps"]))
    return out


def ckpt(a, o, s, k):
    return DATA / f"ckpt_{a}_{o}_s{s}" / f"{k:02d}.pt"


def score(D):
    import torch
    jobs = [(a, o, ckpt(a, o, s, k), 680000, 2000) for a, o, s in RUNS for k in range(1, 25)]
    assert all(j[2].exists() for j in jobs)
    with ProcessPoolExecutor(18) as ex:
        x = np.array([[r[2] for r in z] for z in ex.map(rollout, jobs)]).reshape(30, 24, 2000)
    np.save(D / "score.npy", x)
    mean, cv = x.mean(2), np.sort(x, 2)[:, :, -100:].mean(2)
    J, sel = .75 * mean + .25 * cv, {}
    for i, (a, o, s) in enumerate(RUNS):
        final = torch.load(DATA / f"dqn_{a}_{o}_s{s}.pt", weights_only=True)
        same = [k for k in range(1, 25) if all(torch.equal(v, final[n]) for n, v in torch.load(ckpt(a, o, s, k), weights_only=True).items())]
        assert len(same) == 1
        curve = [float(r["val_shortfall_bps"]) for r in csv.DictReader(open(DATA / f"m3_dqn_curve_{a}_{o}_s{s}.csv"))]
        assert int(np.argmin(curve)) + 1 == same[0] and len(curve) == 24
        sel[f"{a}_{o}_s{s}"] = {"primary": same[0], "mean": int(mean[i].argmin()) + 1, "J": int(J[i].argmin()) + 1, "curve": curve,
                                "mean_2000": mean[i].tolist(), "J_2000": J[i].tolist(), "sha256_primary": sha(ckpt(a, o, s, same[0]))}
    json.dump(sel, open(D / "checkpoints.json", "w"), indent=1)


def evaluate(D):
    from run import networks  # Task 002's list of existing networks
    old = [n for n in networks() if n[0] != "dqn_original"]
    want = {tuple(l.split()) for l in open(ROOT / "research/task003/checkpoints.sha256")}
    assert len(old) == 15 and {(sha(p), p.name) for _, _, p in old} <= want
    names, jobs = [], []
    for n, o, p in old:
        names.append([(n, o)]); jobs.append(("original", o, p, 670000, 10000))
    sel = json.load(open(D / "checkpoints.json"))
    for a, o, s in RUNS:
        c, use = sel[f"{a}_{o}_s{s}"], {}
        for k, suffix in (("primary", ""), ("mean", "_mean"), ("J", "_J")):
            use.setdefault(c[k], []).append((f"{a}_s{s}{suffix}", o))
        for k, v in use.items():
            names.append(v); jobs.append((a, o, ckpt(a, o, s, k), 670000, 10000))
    print(len(jobs), "distinct networks")
    with open(D / "actions.csv", "x", newline="") as f, ProcessPoolExecutor(18) as ex:
        w = csv.writer(f)
        w.writerow(["policy", "agent_order", "seed", "actions", "shortfall_bps"])
        for ns, rows in zip(names, ex.map(rollout, jobs)):
            for n, o in ns:
                w.writerows([n, o, s, a, x] for s, a, x in rows)


if __name__ == "__main__":
    {"score": score, "eval": evaluate}[sys.argv[1]](Path(sys.argv[2]))
