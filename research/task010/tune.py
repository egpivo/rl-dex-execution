"""tune.py grid RUNDIR | select RUNDIR: one-coefficient rules on the split (AS) and sizes (AZ) action sets."""
import importlib.util, json, sys
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("t8tune", R / "task008/tune.py")
t8 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t8)
G, O, OBJ, NAME = t8.GRID, t8.O, t8.OBJ, {"AS": "split", "AZ": "sizes"}

if __name__ == "__main__":
    D = Path(sys.argv[2])
    if sys.argv[1] == "grid":
        (D / "grid.txt").write_text("".join(f"{o}:{f}:0:{c:.8g}\n" for f in NAME for o in O for c in G["CL"]) + "".join(f"{o}:{f}:{c:.8g}:0\n" for f in NAME for o in O for c in G["LI"][1:]))
        sys.exit()
    t, sel, edge = pd.read_csv(D / "tune.csv"), {}, []
    assert (t.failed_paths == 0).all() and len(t) == 6 * 139
    L = (R / "task009/results/policies_base.txt").read_text().splitlines()
    for f, a in NAME.items():
        for o in O:
            for k, lam in OBJ.items():
                d = t[(t.form == f) & (t.agent_order == o)].assign(J=lambda z: (1 - lam) * z["mean"] + lam * z.cvar95)
                for m, col, g, z in (("quad", "eta", G["CL"], d[d.kappa == 0]), ("lin", "kappa", G["LI"], d[d.eta == 0])):
                    b = z.sort_values(["J", col]).iloc[0]
                    sel[f"{a}|{o}|{m}_{k}"] = {"coef": float(b[col]), "value": float(b.J)}
                    if b[col] >= g[-1] * .999:
                        edge.append((a, o, m, k))
                    L.append(f"{m}{f}_{k}:{o}:{f}:" + (f"0:{b[col]:.10g}" if m == "quad" else f"{b[col]:.10g}:0"))
    print("at upper edge:", edge)
    json.dump(sel, open(D / "selection.json", "w"), indent=1)
    (D / "policies.txt").write_text("\n".join(L) + "\n")
