"""Task 002 runner. `train` fits the ten authorized replicates with the original script; `evaluate` runs every
frozen network greedily through the original bridge and stores its action strings and shortfalls."""
import csv, hashlib, json, os, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
S = ROOT / "scripts/rl_equilibrium"
sys.path.insert(0, str(S))
CFG = json.loads((HERE / "config.json").read_text())
OUT = ROOT / "data/rl_equilibrium"  # where the original script writes; Git-ignored
FROZEN = Path(os.environ.get("FROZEN_DIR", ROOT / ".baseline/data/rl_equilibrium"))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tag(order, seed):
    return f"{CFG['training']['new_cells'][order]}_s{seed}"


def train_one(job):
    order, seed = job
    t = CFG["training"]
    ckpt = OUT / f"dqn_{tag(order, seed)}.pt"
    assert not ckpt.exists(), f"refusing to overwrite {ckpt}"
    cmd = [sys.executable, "-u", "dqn_train.py", "--episodes", str(t["episodes"]), "--eval-every", str(t["eval_every"]),
           "--n-val", str(t["n_val"]), "--n-test", "1", "--train-penalty", str(t["train_penalty"]),
           "--mode", CFG["market"], "--agent-order", order, "--seed", str(seed), "--tag", tag(order, seed)]
    t0 = time.time()
    with (OUT / f"train_{tag(order, seed)}.log").open("w") as fh:
        rc = subprocess.run(cmd, cwd=S, stdout=fh, stderr=subprocess.STDOUT).returncode
    r = {"tag": tag(order, seed), "order": order, "framework_seed": seed, "cmd": cmd[1:], "returncode": rc,
         "seconds": round(time.time() - t0), "sha256": sha(ckpt) if rc == 0 else None}
    print(json.dumps(r), flush=True)
    return r


def networks():
    """(policy name, order, checkpoint path) for every network, frozen first."""
    out = [("dqn_original", o, FROZEN / f"dqn_{t}.pt") for o, t in CFG["frozen"].items()]
    for s in CFG["training"]["framework_seeds"]:
        out.append((f"dqn_s{s}", "before", FROZEN / f"dqn_trainseed_{s}.pt"))
        out += [(f"dqn_s{s}", o, OUT / f"dqn_{tag(o, s)}.pt") for o in CFG["training"]["new_cells"]]
    return out


def eval_one(job):
    (name, order, path), base, n = job
    import torch
    from dqn_core import QNet, greedy_action
    from gym_env import AmmExecutionEnv
    torch.set_num_threads(1)
    rows = []
    with AmmExecutionEnv(mode=CFG["market"]) as env:
        net = QNet(env.obs_dim, env.n_actions)
        net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        net.eval()
        for seed in range(base, base + n):
            obs, _ = env.reset(seed=seed, mode=CFG["market"], agent_order=order, completion_rule="forced_terminal")
            acts, done = "", False
            while not done:
                a = greedy_action(net, obs)
                acts += str(a)
                obs, _, done, _, info = env.step(a)
            rows.append([name, order, seed, acts, info["summary"]["shortfall_bps"]])
    return rows


def main():
    cmd = sys.argv[1]
    if cmd == "train":
        OUT.mkdir(parents=True, exist_ok=True)
        jobs = [(o, s) for o in CFG["training"]["new_cells"] for s in CFG["training"]["framework_seeds"]]
        with ThreadPoolExecutor(10) as ex:
            res = list(ex.map(train_one, jobs))
        (OUT / "task002_training.json").write_text(json.dumps(res, indent=1) + "\n")
        sys.exit(any(r["returncode"] for r in res))
    if cmd == "evaluate":
        out = Path(sys.argv[2])
        base = int(sys.argv[3]) if len(sys.argv) > 3 else CFG["evaluation"]["seed_base"]
        n = int(sys.argv[4]) if len(sys.argv) > 4 else CFG["evaluation"]["n_paths"]
        assert not out.exists(), f"refusing to overwrite {out}"
        nets = [x for x in networks() if x[2].exists() or len(sys.argv) <= 3]
        print(json.dumps({f"{a}/{o}": sha(p) for a, o, p in nets}, indent=1))
        with ProcessPoolExecutor(10) as ex, out.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["policy", "agent_order", "seed", "actions", "shortfall_bps"])
            for rows in ex.map(eval_one, [(x, base, n) for x in nets]):
                w.writerows(rows)


if __name__ == "__main__":
    main()
