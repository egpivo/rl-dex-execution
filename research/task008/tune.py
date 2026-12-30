"""Rules: PROTOCOL.md. tune.py grid OUTDIR | select OUTDIR"""
import json, sys
from pathlib import Path
import pandas as pd

O, OBJ = ["before", "random", "after"], {"mean": 0., "J": .25}
CELLS = {"base": "", "const_5": "--set constant=0.0005", "const_30": "--set constant=0.003", "const_100": "--set constant=0.01",
         **{f"{a}_{n}": f"--set {a}={v}" for a in ("a_all", "a_own", "a_rival", "a_oracle") for n, v in (("half", .5), ("double", 2))},
         "low_fees": f"--set fees={1 / 6!r}", "gas_0": "--gas 0", "gas_10": "--gas 10", "arb_0.2": "--set arb_speed=0.2", "arb_0.5": "--set arb_speed=0.5"}
C = 5.753333333333333  # Form::QuadraticInverse.scale(50)
CHI = {"mean": {"before": 384 * C, "random": 384 * C, "after": 240 * C}, "J": {"before": 600 * C, "random": 480 * C, "after": 480 * C}}
KAPPA = {"mean": {"before": 20.725, "random": 13.1, "after": 13.05}, "J": {"before": 20.725, "random": 20.725, "after": 20.75}}
GRID = {"CL": [0, 1, 2, 5, 10, 15, 20, 25, 30, 35, 40, 45] + [50 * 1.1 ** k for k in range(58)], "LI": [0] + [.5 * 1.1 ** k for k in range(69)]}
EXT = {"const_100": [50 * 1.1 ** k for k in range(58, 70)]}  # the only optimum at a grid edge in the first pass; see PROTOCOL.md

if __name__ == "__main__":
    D = Path(sys.argv[2])
    if sys.argv[1] == "grid":
        assert len(CELLS) == 17 and all(len(g) == 70 for g in GRID.values())
        (D / "grid.txt").write_text("".join(f"{o}:CL:0:{c:.8g}\n" for o in O for c in GRID["CL"]) + "".join(f"{o}:LI:{c:.8g}:0\n" for o in O for c in GRID["LI"]))
        (D / "cells.txt").write_text("".join(f"{n} {f}".rstrip() + "\n" for n, f in CELLS.items()))
        for n, g in EXT.items():
            (D / f"grid2_{n}.txt").write_text("".join(f"{o}:CL:0:{c:.8g}\n" for o in O for c in g))
        sys.exit()
    sel, edge = {}, []
    for n in CELLS:
        t = pd.concat([pd.read_csv(D / f"{f}_{n}.csv") for f in (["tune", "tune2"] if n in EXT else ["tune"])], ignore_index=True)
        assert (t.failed_paths == 0).all() and len(t) == 420 + 3 * len(EXT.get(n, []))
        L, sel[n] = [], {}
        for o in O:
            L += [f"published:{o}:LI:16:0", f"twap:{o}:twap"]
            sel[n][o] = {}
            for k, lam in OBJ.items():
                L += [f"quad_{k}:{o}:CL:0:{CHI[k][o]:.10g}", f"lin_{k}:{o}:LI:{KAPPA[k][o]}:0"]
                for f, r, col in (("CL", "quad", "eta"), ("LI", "lin", "kappa")):
                    d = t[(t.agent_order == o) & (t.form == f)]
                    b = d.assign(J=(1 - lam) * d["mean"] + lam * d.cvar95).sort_values(["J", col]).iloc[0]
                    sel[n][o][f"{r}_{k}"] = {"coef": float(b[col]), "value": float(b.J)}
                    if b[col] >= max(GRID[f] + (EXT.get(n, []) if f == "CL" else [])) * .999:
                        edge.append([n, o, r, k])
                    L.append(f"{r}re_{k}:{o}:" + (f"CL:0:{b[col]:.10g}" if f == "CL" else f"LI:{b[col]:.10g}:0"))
        (D / f"policies_{n}.txt").write_text("\n".join(L) + "\n")
    json.dump({"at_upper_edge": edge, "selected": sel}, open(D / "selection.json", "w"), indent=1)
    print("at upper edge:", edge)
