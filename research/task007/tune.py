"""Rules: PROTOCOL.md. tune.py grid OUTDIR | select OUTDIR"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

O, OBJ = ["before", "random", "after"], {"mean": 0., "J": .25}
CELLS = {f"{g}_{q}": (q, 2. if g == "fixed" else 2. * q / 50) for q in (5, 10, 25, 50, 100) for g in ("fixed", "prop") if not (g == "prop" and q == 50)}
C5 = {"mean": {"before": 384, "random": 384, "after": 240}, "J": {"before": 600, "random": 480, "after": 480}}
C = 5.753333333333333  # Form::QuadraticInverse.scale(50) in charge_forms.rs
QI0, QL0 = [50 * 1.1 ** k for k in range(58)], [0] + [50 * 1.35 ** k for k in range(17)]
LOW, HIGH = [0, 1, 2, 5, 10, 15, 20, 25, 30, 35, 40, 45], [50 * 1.35 ** k for k in range(17, 21)]  # extension, see PROTOCOL.md
QI, QL = LOW + QI0, QL0 + HIGH

if __name__ == "__main__":
    D = Path(sys.argv[2])
    if sys.argv[1] == "grid":
        (D / "grid.txt").write_text("".join(f"{o}:CL:{a}:{c:.8g}\n" for o in O for a, c in [(0, c) for c in QI0] + [(a, c) for a in range(0, 121, 10) for c in QL0]))
        (D / "grid2.txt").write_text("".join(f"{o}:CL:{a}:{c:.8g}\n" for o in O for a, c in [(0, c) for c in LOW[1:]] + [(a, c) for a in range(0, 121, 10) for c in HIGH]))
        (D / "cells.txt").write_text("".join(f"{n} {q} {g:g}\n" for n, (q, g) in CELLS.items()))
        sys.exit()
    sel, edge, nc = {}, [], 0
    qi, ql = {f"{c:.8g}" for c in QI}, {f"{c:.8g}" for c in QL}
    for n in CELLS:
        t = pd.concat([pd.read_csv(D / f"{f}_{n}.csv", dtype={"eta": str}) for f in ("tune", "tune2")], ignore_index=True)
        assert (t.failed_paths == 0).all()
        nc += len(t)
        t["chi"] = t.eta.astype(float)
        sel[n] = {}
        for o in O:
            d = t[t.agent_order == o]
            sel[n][o] = {}
            for k, lam in OBJ.items():
                for r, m in (("retuned", (d.kappa == 0) & d.eta.isin(qi)), ("full", d.eta.isin(ql))):
                    b = d[m].assign(J=(1 - lam) * d["mean"] + lam * d.cvar95).sort_values(["J", "chi", "kappa"]).iloc[0]
                    sel[n][o][f"{r}_{k}"] = {"alpha": float(b.kappa), "chi": float(b.chi), "value": float(b.J), "mean": float(b["mean"]), "cvar95": float(b.cvar95)}
                    if b.chi >= (QI if r == "retuned" else QL)[-1] * .999 or (r == "full" and b.kappa == 120):
                        edge.append([n, o, r, k, float(b.kappa), float(b.chi)])
    json.dump({"candidates": nc, "at_upper_edge": edge, "selected": sel}, open(D / "selection.json", "w"), indent=1)
    for n, (q, _) in CELLS.items():
        L = []
        for o in O:
            L += [f"published:{o}:LI:16:0", f"twap:{o}:twap", f"full_untuned:{o}:CL:30:{10 * q}"]
            for k in OBJ:
                c = C5[k][o] * C
                f5 = sel["fixed_50"][o][f"full_{k}"]
                for m, a, x in (("fixed", 0, c), ("proportional", 0, c * q / 50), ("intercept", 0, c + 10 * (q - 50)), ("retuned", 0, sel[n][o][f"retuned_{k}"]["chi"]),
                                ("fullscaled", f5["alpha"], f5["chi"] * q / 50), ("full", sel[n][o][f"full_{k}"]["alpha"], sel[n][o][f"full_{k}"]["chi"])):
                    L.append(f"{m}_{k}:{o}:CL:{a:g}:{x:.10g}")
        (D / f"policies_{n}.txt").write_text("\n".join(L) + "\n")
    L = []
    for o in O:
        L += [f"published:{o}:LI:16:0", f"twap:{o}:twap", f"aware:{o}:QW:{4 if o == 'before' else 3}:240"]
        for k in OBJ:
            f5 = sel["fixed_50"][o][f"full_{k}"]
            L += [f"quadratic_{k}:{o}:QI:0:{C5[k][o]}", f"full_{k}:{o}:CL:{f5['alpha']:g}:{f5['chi']:.10g}"]
    (D / "policies_mix.txt").write_text("\n".join(L) + "\n")
    print(nc, "candidates; at upper edge:", edge)
