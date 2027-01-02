"""networks.py PATHS.csv OUT.csv: greedy rollouts of the 18 frozen networks on supplied price paths."""
import csv, importlib.util, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

R = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("t2run", R / "task002/run.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)


def one(job):
    (name, order, path), src = job
    import torch
    from dqn_core import QNet, greedy_action
    from gym_env import AmmExecutionEnv
    torch.set_num_threads(1); rows = []
    with AmmExecutionEnv(mode="dynamic_duopoly") as env, open(src) as f:
        net = QNet(env.obs_dim, env.n_actions)
        net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True)); net.eval()
        rd = csv.reader(f); next(rd)
        for seed, *p in rd:
            obs, _ = env.reset(seed=int(seed), agent_order=order, completion_rule="forced_terminal", prices=[float(x) for x in p])
            acts, done = "", False
            while not done:
                a = greedy_action(net, obs); acts += str(a)
                obs, _, done, _, info = env.step(a)
            rows.append([name, order, seed, acts, info["summary"]["shortfall_bps"]])
    return rows


if __name__ == "__main__":
    nets = t2.networks(); want = {tuple(l.split()) for l in open(R / "task003/checkpoints.sha256")}
    assert len(nets) == 18 and {(t2.sha(p), p.name) for _, _, p in nets} == want
    with open(sys.argv[2], "x", newline="") as f, ProcessPoolExecutor(18) as ex:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["policy", "agent_order", "seed", "actions", "shortfall_bps"])
        for rows in ex.map(one, [(n, sys.argv[1]) for n in nets]):
            w.writerows(rows)
