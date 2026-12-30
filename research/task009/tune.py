"""Rules: PROTOCOL.md. tune.py grid RUNDIR | select RUNDIR (needs research/task008/results)"""
import json, sys
from pathlib import Path
import pandas as pd

T8 = Path(__file__).resolve().parents[1] / "task008"
sys.path.insert(1, str(T8))
import importlib.util
_s = importlib.util.spec_from_file_location("t8tune", T8 / "tune.py")
t8 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t8)
CELLS, O, OBJ = t8.CELLS, t8.O, t8.OBJ
N = [*range(1, 26), 30, 40, 50]

if __name__ == "__main__":
    D = Path(sys.argv[2])
    if sys.argv[1] == "grid":
        (D / "grid.txt").write_text("".join(f"{o}:SL:{r}:{n}\n" for o in O for r in "GPSC" for n in N))
        (D / "cells.txt").write_text("".join(f"{n} {f}".rstrip() + "\n" for n, f in CELLS.items()))
        sys.exit()
    sel = {}
    for c in CELLS:
        t = pd.read_csv(D / f"tune_{c}.csv")
        assert (t.failed_paths == 0).all() and len(t) == 3 * 4 * len(N)
        sel[c] = {o: {} for o in O}
        for o in O:
            for k, lam in OBJ.items():
                for m, rs in (("same", "G"), ("free", "PSC")):
                    d = t[(t.agent_order == o) & t.kappa.isin(list(rs))]
                    b = d.assign(J=(1 - lam) * d["mean"] + lam * d.cvar95).sort_values(["J", "eta", "kappa"]).iloc[0]
                    sel[c][o][f"{m}_{k}"] = {"route": b.kappa, "n": int(b.eta), "value": float(b.J)}
    json.dump(sel, open(D / "selection.json", "w"), indent=1)
    for c in CELLS:
        L = (T8 / f"results/policies_{c}.txt").read_text().splitlines()
        for o in O:
            for m in ("same", "free"):
                for k in OBJ:
                    for tag, s in (("", sel["base"]), ("re", sel[c])):
                        z = s[o][f"{m}_{k}"]
                        L.append(f"{m}{tag}_{k}:{o}:SL:{z['route']}:{z['n']}")
        (D / f"policies_{c}.txt").write_text("\n".join(L) + "\n")
