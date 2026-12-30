"""networks.py RUNDIR: greedy rollouts of the 18 frozen networks in the baseline market, by Task 007's code."""
import csv, importlib.util, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "task007"))
_s = importlib.util.spec_from_file_location("t7net", Path(__file__).resolve().parents[1] / "task007/networks.py")
t7 = importlib.util.module_from_spec(_s); sys.modules["t7net"] = t7; _s.loader.exec_module(t7)

if __name__ == "__main__":
    nets = t7.t2.networks()
    want = {tuple(l.split()) for l in open(Path(__file__).resolve().parents[1] / "task003/checkpoints.sha256")}
    assert len(nets) == 18 and {(t7.t2.sha(p), p.name) for _, _, p in nets} == want
    with open(Path(sys.argv[1]) / "base_actions.csv", "x", newline="") as f, ProcessPoolExecutor(18) as ex:
        w = csv.writer(f)
        w.writerow(["policy", "agent_order", "seed", "actions", "shortfall_bps"])
        for _, rows in ex.map(t7.one, [(n, "base", 660000, [.5] * 10000, {}) for n in nets]):
            w.writerows(rows)
