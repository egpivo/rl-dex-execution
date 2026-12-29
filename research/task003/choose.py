"""Choose parameters on validation. Usage: choose.py TUNING.csv OUT.json. Rules: PROTOCOL.md."""
import json, sys
from pathlib import Path
import pandas as pd

CFG = json.loads((Path(__file__).parent / "config.json").read_text())
t = pd.read_csv(sys.argv[1])
bad = t[(t.failed_paths > 0) | t[["mean", "cvar95"]].isna().any(axis=1)]
ok = t.drop(bad.index)
out = {"n_candidates": len(t), "excluded": bad.to_dict("records"), "at_upper_edge": [], "selected": {}}
for o in ["before", "random", "after"]:
    out["selected"][o] = {}
    for fam, d in (("original", ok[ok.eta == 0]), ("risk_aware", ok)):
        d = d[d.agent_order == o]
        for lam in [CFG["lambda_primary"], *CFG["lambda_secondary"]]:
            r = d.assign(J=(1 - lam) * d["mean"] + lam * d.cvar95).sort_values(["J", "eta", "kappa"]).iloc[0]
            out["selected"][o].setdefault(fam, {})[str(lam)] = {
                "policy": f"rule_k{r.kappa:g}_e{r.eta:g}", **{c: float(r[c]) for c in ["kappa", "eta", "J", "mean", "sd", "cvar95", "mean_sq_remaining"]}}
            for ax in ("kappa", "eta"):
                if r[ax] == t[ax].max() and t[ax].max() > 0:
                    out["at_upper_edge"].append([o, fam, lam, ax])
s = {(p["policy"], o, p["kappa"], p["eta"]) for o, f in out["selected"].items() for d in f.values() for p in d.values()}
out["policy_args"] = [f"{n}:{o}:{k:g}:{e:g}" for n, o, k, e in sorted(s)]
Path(sys.argv[2]).write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out["selected"], indent=0), out["at_upper_edge"], len(bad))
