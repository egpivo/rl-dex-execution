"""compare_rules.py TASK CELL EPISODES.csv: re-run mean and CVaR95 of every rule against the committed results; exit 1 above 0.05 bps."""
import hashlib, json, sys
from pathlib import Path
import pandas as pd

task, cell, path = sys.argv[1:]
R = Path(__file__).resolve().parents[1] / f"research/task{task}/results"
same = f"{hashlib.sha256(Path(path).read_bytes()).hexdigest()}  {cell}_episodes.csv" in (R / "data.sha256").read_text().splitlines()
ref = json.loads((R / "analysis.json").read_text())["cells"][cell]
ep = pd.read_csv(path, usecols=["policy", "agent_order", "shortfall_bps"])
n = worst = 0
for (o, p), x in ep.groupby(["agent_order", "policy"]).shortfall_bps:
    new = {"mean": x.mean(), "cvar95": x.nlargest(len(x) // 20).mean()}
    for k, v in new.items():
        n, worst = n + 1, max(worst, abs(v - ref[o]["policies"][p][k]))
ok = n > 0 and worst <= .05
print(f"{'OK  ' if ok else 'DIFF'}  {cell:<15} {n} numbers, largest difference {worst:.1e} bps, file {'identical' if same else 'not byte-identical'}")
sys.exit(not ok)
