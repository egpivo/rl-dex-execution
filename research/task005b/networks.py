"""networks.py SIGMAS.csv OUT.csv: greedy rollouts of the 18 frozen networks under per-seed volatility."""
import csv, importlib.util, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

_s = importlib.util.spec_from_file_location("t2run", Path(__file__).resolve().parents[1] / "task002/run.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)


def one(job):
    (name, order, path), sig = job
    import torch
    from dqn_core import QNet, greedy_action
    from gym_env import AmmExecutionEnv
    torch.set_num_threads(1)
    rows = []
    with AmmExecutionEnv(mode="dynamic_duopoly") as env:
        net = QNet(env.obs_dim, env.n_actions)
        net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        net.eval()
        for seed, s in sig:
            obs, _ = env.reset(seed=seed, mode="dynamic_duopoly", agent_order=order, completion_rule="forced_terminal", sigma=s)
            acts, done = "", False
            while not done:
                a = greedy_action(net, obs)
                acts += str(a)
                obs, _, done, _, info = env.step(a)
            rows.append([name, order, seed, acts, info["summary"]["shortfall_bps"]])
    return rows


if __name__ == "__main__":
    sig = [(int(r["seed"]), float(r["sigma"])) for r in csv.DictReader(open(sys.argv[1]))]
    nets = t2.networks()
    want = {tuple(l.split()) for l in open(Path(__file__).resolve().parents[1] / "task003/checkpoints.sha256")}
    assert len(nets) == 18 and {(t2.sha(p), p.name) for _, _, p in nets} == want
    assert not Path(sys.argv[2]).exists()
    with ProcessPoolExecutor(16) as ex, open(sys.argv[2], "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["policy", "agent_order", "seed", "actions", "shortfall_bps"])
        for rows in ex.map(one, [(n, sig) for n in nets]):
            w.writerows(rows)
