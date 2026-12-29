"""networks.py RUNDIR: greedy rollouts of the 18 frozen networks in every order-size cell and volatility scenario."""
import csv, importlib.util, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tune import CELLS

_s = importlib.util.spec_from_file_location("t2run", Path(__file__).resolve().parents[1] / "task002/run.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)


def one(job):
    (name, order, path), cell, base, sig, extra = job
    import torch
    from dqn_core import QNet, greedy_action
    from gym_env import AmmExecutionEnv
    torch.set_num_threads(1)
    rows = []
    with AmmExecutionEnv(mode="dynamic_duopoly") as env:
        net = QNet(env.obs_dim, env.n_actions)
        net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        net.eval()
        for i in range(10000):
            obs, _ = env.reset(seed=base + i, mode="dynamic_duopoly", agent_order=order, completion_rule="forced_terminal", sigma=sig[i], **extra)
            acts, done = "", False
            while not done:
                a = greedy_action(net, obs)
                acts += str(a)
                obs, _, done, _, info = env.step(a)
            rows.append([name, order, base + i, acts, info["summary"]["shortfall_bps"]])
    return cell, rows


if __name__ == "__main__":
    D, nets = Path(sys.argv[1]), t2.networks()
    want = {tuple(l.split()) for l in open(Path(__file__).resolve().parents[1] / "task003/checkpoints.sha256")}
    assert len(nets) == 18 and {(t2.sha(p), p.name) for _, _, p in nets} == want
    work = {n: (630000, [.5] * 10000, {"quantity": float(q), "gas": g}) for n, (q, g) in CELLS.items()}
    for s in ("S1", "S2"):
        work[s] = (610000, [float(r["sigma"]) for r in csv.DictReader(open(D / f"{s}.csv"))], {})
    fh = {c: open(D / f"{c}_actions.csv", "x", newline="") for c in work}
    w = {c: csv.writer(f) for c, f in fh.items()}
    for c in w:
        w[c].writerow(["policy", "agent_order", "seed", "actions", "shortfall_bps"])
    with ProcessPoolExecutor(16) as ex:
        for c, rows in ex.map(one, [(n, c, *work[c]) for c in work for n in nets]):
            w[c].writerows(rows)
            fh[c].flush()
