"""scenarios.py E1_DAILY.csv OUTDIR: volatility files for part D."""
import hashlib, json, sys
import numpy as np
import pandas as pd

assert hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest() == "05ac81ba5dd518a72546c45db191c87f85dcbbd6f605d27c65d386b29a47cd75"
s = np.sqrt(365 * pd.read_csv(sys.argv[1]).rv1.dropna().to_numpy())
assert len(s) == 885
pick, rms = np.random.default_rng(20261234).choice(s, 10000), float(np.sqrt((s ** 2).mean()))
for n, x in (("S1", np.full(10000, rms)), ("S2", pick)):
    pd.DataFrame({"seed": np.arange(610000, 620000), "sigma": x}).to_csv(f"{sys.argv[2]}/{n}.csv", index=False)
json.dump({"rms": rms, "s2_realized_rms": float(np.sqrt((pick ** 2).mean()))}, open(f"{sys.argv[2]}/scenarios.json", "w"))
