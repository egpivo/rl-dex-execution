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
G = t8.GRID

if __name__ == "__main__":
    D = Path(sys.argv[2])
    if sys.argv[1] == "grid":
        (D / "grid.txt").write_text("".join(f"{o}:SL:{r}:{n}\n" for o in O for r in "GPSC" for n in N))
        (D / "grid2.txt").write_text("".join(f"{o}:SL:O:{n}\n" for o in O for n in N) + "".join(f"{o}:FL:0:{c:.8g}\n" for o in O for c in G["CL"]) + "".join(f"{o}:FL:{c:.8g}:0\n" for o in O for c in G["LI"][1:]))
        (D / "grid3.txt").write_text("".join(f"{o}:FL:0:{c:.8g}\n" for o in O for c in t8.EXT["const_100"]))  # see PROTOCOL.md
        (D / "cells.txt").write_text("".join(f"{n} {f}".rstrip() + "\n" for n, f in CELLS.items()))
        sys.exit()
    sel, edge = {}, []
    for c in CELLS:
        t = pd.concat([pd.read_csv(D / f"{f}_{c}.csv", dtype={"kappa": str}) for f in ("tune", "tune2", "tune3")[: 3 if c in t8.EXT else 2]], ignore_index=True)
        assert (t.failed_paths == 0).all() and len(t) == 3 * (5 * len(N) + 139 + len(t8.EXT.get(c, [])))
        fl = t[t.form == "FL"].assign(kappa=lambda d: d.kappa.astype(float))
        sel[c] = {o: {} for o in O}
        for o in O:
            for k, lam in OBJ.items():
                for m, rs in (("same", "G"), ("free", "PSCO")):
                    d = t[(t.agent_order == o) & (t.form == "SL") & t.kappa.isin(list(rs))]
                    b = d.assign(J=(1 - lam) * d["mean"] + lam * d.cvar95).sort_values(["J", "eta", "kappa"]).iloc[0]
                    sel[c][o][f"{m}_{k}"] = {"route": b.kappa, "n": int(b.eta), "value": float(b.J)}
                for m, col, d in (("fquad", "eta", fl[fl.kappa == 0]), ("flin", "kappa", fl[fl.eta == 0])):
                    d = d[d.agent_order == o]
                    b = d.assign(J=(1 - lam) * d["mean"] + lam * d.cvar95).sort_values(["J", col]).iloc[0]
                    sel[c][o][f"{m}_{k}"] = {"coef": float(b[col]), "value": float(b.J)}
                    if b[col] >= (G["CL"] + t8.EXT.get(c, []) if m == "fquad" else G["LI"])[-1] * .999:
                        edge.append([c, o, m, k])
    print("at upper edge:", edge)
    json.dump(sel, open(D / "selection.json", "w"), indent=1)
    for c in CELLS:
        L = (T8 / f"results/policies_{c}.txt").read_text().splitlines()
        for o in O:
            for m in ("same", "free"):
                for k in OBJ:
                    for tag, s in (("", sel["base"]), ("re", sel[c])):
                        z = s[o][f"{m}_{k}"]
                        L.append(f"{m}{tag}_{k}:{o}:SL:{z['route']}:{z['n']}")
            for m2 in ("fquad", "flin"):
                for k in OBJ:
                    for tag, s in (("", sel["base"]), ("re", sel[c])):
                        z = s[o][f"{m2}_{k}"]["coef"]
                        L.append(f"{m2}{tag}_{k}:{o}:FL:" + (f"0:{z:.10g}" if m2 == "fquad" else f"{z:.10g}:0"))
        (D / f"policies_{c}.txt").write_text("\n".join(L) + "\n")
