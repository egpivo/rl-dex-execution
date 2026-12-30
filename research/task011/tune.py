"""Rules: PROTOCOL.md. tune.py grid RUNDIR | extend RUNDIR | select RUNDIR"""
import importlib.util, json, sys
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("t8tune", R / "task008/tune.py")
t8 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t8)
O, OBJ, G = t8.O, t8.OBJ, t8.GRID
N = [*range(1, 26), 30, 40, 50]
CELLS = {"neg_half": "--set a_all=-0.5", "neg_one": "--set a_all=-1", "neg_double": "--set a_all=-2"}
# name: (form, column holding the coefficient, line)
URG = {"quad": ("CL", "eta", "CL:0:{}"), "lin": ("LI", "kappa", "LI:{}:0"), "fquad": ("FL", "eta", "FL:0:{}"), "flin": ("FL", "kappa", "FL:{}:0")}
grid = lambda r: G["CL" if "quad" in r else "LI"]


def table(D, c, r, o):
    f, col, _ = URG[r]
    t = pd.concat([pd.read_csv(p, dtype={"kappa": str}) for p in (D / f"tune_{c}.csv", D / f"tuneext_{c}.csv") if p.exists()], ignore_index=True)
    assert (t.failed_paths == 0).all()
    d = t[(t.agent_order == o) & (t.form == f)].copy()
    d["kappa"] = d.kappa.astype(float)
    if f == "FL":
        d = d[d["kappa" if col == "eta" else "eta"] == 0]
    return d, col


def best(d, lam, by):
    return d.assign(J=(1 - lam) * d["mean"] + lam * d.cvar95).sort_values(["J", *by]).iloc[0]


def edges(D, c):
    out = []
    for r in URG:
        for o in O:
            for k, lam in OBJ.items():
                d, col = table(D, c, r, o)
                if best(d, lam, [col])[col] >= d[col].max() * .999:
                    out.append([r, o, k])
    return out


if __name__ == "__main__":
    D = Path(sys.argv[2])
    if sys.argv[1] == "grid":
        L = [f"{o}:SL:{r}:{n}" for o in O for r in "GPSCO" for n in N]
        L += [f"{o}:{URG[r][2].format(f'{c:.8g}')}" for o in O for r in URG for c in grid(r) if not (r == "flin" and c == 0)]
        (D / "grid.txt").write_text("\n".join(L) + "\n")
        (D / "cells.txt").write_text("".join(f"{n} {f}\n" for n, f in CELLS.items()))
    elif sys.argv[1] == "extend":  # one extension of twelve steps, for the rule at its edge
        for c in CELLS:
            rs = sorted({e[0] for e in edges(D, c)})
            print("first pass, at upper edge:", c, edges(D, c))
            if rs:
                (D / f"gridext_{c}.txt").write_text("".join(f"{o}:{URG[r][2].format(f'{grid(r)[-1] * 1.1 ** j:.8g}')}\n" for r in rs for o in O for j in range(1, 13)))
    else:
        sel = {}
        base = {}
        for ln in (R / "task009/results/policies_base.txt").read_text().splitlines():
            n, o, spec = ln.split(":", 2)
            base[n, o] = spec
        for c in CELLS:
            t = pd.read_csv(D / f"tune_{c}.csv", dtype={"kappa": str})
            assert (t.failed_paths == 0).all() and len(t) == 3 * (5 * len(N) + 279)
            L, sel[c] = [], {o: {} for o in O}
            for o in O:
                L += [f"{n}:{o}:{base[n, o]}" for n in ("published", "twap")]
                for k, lam in OBJ.items():
                    for r, (f, col, line) in URG.items():
                        d, _ = table(D, c, r, o); b = best(d, lam, [col])
                        sel[c][o][f"{r}_{k}"] = {"coef": float(b[col]), "value": float(b.J)}
                        L += [f"{r}re_{k}:{o}:{line.format(f'{b[col]:.10g}')}", f"{r}_{k}:{o}:{base[f'{r}_{k}', o]}"]
                    for m, rs in (("same", "G"), ("free", "PSCO")):
                        d = t[(t.agent_order == o) & (t.form == "SL") & t.kappa.isin(list(rs))]
                        b = best(d, lam, ["eta", "kappa"])
                        sel[c][o][f"{m}_{k}"] = {"route": b.kappa, "n": int(b.eta), "value": float(b.J)}
                        L += [f"{m}re_{k}:{o}:SL:{b.kappa}:{int(b.eta)}", f"{m}_{k}:{o}:{base[f'{m}_{k}', o]}"]
            assert len(L) == 3 * 26
            (D / f"policies_{c}.txt").write_text("\n".join(L) + "\n")
            sel[c]["still_at_upper_edge"] = edges(D, c)
        json.dump(sel, open(D / "selection.json", "w"), indent=1)
        print({c: sel[c]["still_at_upper_edge"] for c in CELLS})
