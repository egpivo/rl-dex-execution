"""scenarios.py E1_DAILY.csv OUTDIR: per-seed volatility files. Rules: PROTOCOL.md."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

BASE, N = 600000, 10000
raw = Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest() == "05ac81ba5dd518a72546c45db191c87f85dcbbd6f605d27c65d386b29a47cd75"
d = pd.read_csv(sys.argv[1])
assert len(d) == 948 and (pd.to_datetime(d.day).diff().dropna().dt.days == 1).all()
s = np.sqrt(365 * d.rv1)
v = np.flatnonzero(s.notna())
assert len(v) == 885 and d.eligible[v].all() and d.eligible.sum() == 940
rms = float(np.sqrt((s[v] ** 2).mean()))
rng = np.random.default_rng(20261230)
b = np.array([np.sqrt(np.nanmean((s.to_numpy()[(rng.integers(0, 942, 136)[:, None] + np.arange(7)).ravel()[:948]]) ** 2)) for _ in range(4000)])
lo, hi = np.quantile(b, [.025, .975])
pick = np.random.default_rng(20261231).choice(v, N)
seeds, out = np.arange(BASE, BASE + N), Path(sys.argv[2])
for n, x in {"S0": .5, "S1": rms, "S1lo": lo, "S1hi": hi}.items():
    pd.DataFrame({"seed": seeds, "sigma": x}).to_csv(out / f"{n}.csv", index=False)
pd.DataFrame({"seed": seeds, "sigma": s.to_numpy()[pick], "day": d.day.to_numpy()[pick]}).to_csv(out / "S2.csv", index=False)
json.dump({"rms": rms, "rms_block_bootstrap_95": [lo, hi], "mean_sigma_day": float(s.mean()), "days": len(v), "s2_realized_rms": float(np.sqrt((s.to_numpy()[pick] ** 2).mean())), "s2_distinct_days": len(set(pick)),
           "sha256": {n: hashlib.sha256((out / f"{n}.csv").read_bytes()).hexdigest() for n in ("S0", "S1", "S1lo", "S1hi", "S2")}}, open(out / "scenarios.json", "w"), indent=1)
print(open(out / "scenarios.json").read())
