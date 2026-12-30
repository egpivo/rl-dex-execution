"""train.py SET ORDER SEED [dqn_train options]: the original training script, unchanged, on another action set.
Every scored network is also kept, so a checkpoint can be chosen later on more paths."""
import os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/rl_equilibrium"))
aset, order, seed = sys.argv[1:4]
os.environ["RL_ACTION_SET"] = aset
import torch
import dqn_train

tag = f"{aset}_{order}_s{seed}"
keep, score, n = dqn_train.OUT / f"ckpt_{tag}", dqn_train.evaluate, 0
assert not (dqn_train.OUT / f"dqn_{tag}.pt").exists() and not keep.exists(), "refusing to overwrite"
keep.mkdir(parents=True)


def evaluate(env, net, *a, **k):
    global n
    n += 1
    torch.save(net.state_dict(), keep / f"{n:02d}.pt")
    return score(env, net, *a, **k)


dqn_train.evaluate = evaluate
sys.argv = ["dqn_train.py", "--n-test", "1", "--agent-order", order, "--seed", seed, "--tag", tag, *sys.argv[4:]]
dqn_train.main()
