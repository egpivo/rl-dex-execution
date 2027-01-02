"""tune.py grid|extend|select A|B RUNDIR. Rules: the two protocols. Mean cost only."""
import json, sys
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parents[1]
O, H = ["before", "random", "after"], [15, 30, 50, 90]
CHI = [0, 1, 2, 5, 10, 15, 20, 25, 30, 35, 40, 45] + [50 * 1.1 ** k for k in range(58)]
KAPPA = [0] + [.5 * 1.1 ** k for k in range(69)]
N = [*range(1, 26), 30, 40, 50]
CELLS = {"A": [f"h{h}" for h in H], "B": ["fee"]}
# name: (form, column of the coefficient, line, grid)
URG = {"quad": ("CL", "eta", "CL:0:{}", CHI), "lin": ("LI", "kappa", "LI:{}:0", KAPPA), "fquad": ("FL", "eta", "FL:0:{}", CHI), "flin": ("FL", "kappa", "FL:{}:0", KAPPA)}
RULES = {"A": ["quad"], "B": list(URG)}


def table(D, c, r, o):
    f, col, _, _ = URG[r]
    t = pd.concat([pd.read_csv(p, dtype={"kappa": str}) for p in (D / f"tune_{c}.csv", D / f"tuneext_{c}.csv") if p.exists()], ignore_index=True)
    assert (t.failed_paths == 0).all()
    d = t[(t.agent_order == o) & (t.form == f)].copy()
    d["kappa"] = d.kappa.astype(float)
    if f == "FL":
        d = d[d["kappa" if col == "eta" else "eta"] == 0]
    return d.sort_values(["mean", col]), col


def edges(D, c, rules):
    out = []
    for r in rules:
        for o in O:
            d, col = table(D, c, r, o)
            if d[col].iloc[0] >= d[col].max() * .999:
                out.append([r, o])
    return out


if __name__ == "__main__":
    do, X, D = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    if do == "grid":
        L = [f"{o}:{URG[r][2].format(f'{c:.8g}')}" for o in O for r in RULES[X] for c in URG[r][3] if not (r == "flin" and c == 0)]
        if X == "B":
            L += [f"{o}:SL:{r}:{n}" for o in O for r in "PSCO" for n in N]
        (D / "grid.txt").write_text("\n".join(L) + "\n")
    elif do == "extend":  # one extension of twelve steps, for a rule at the top of its grid
        for c in CELLS[X]:
            e = edges(D, c, RULES[X])
            print("first pass, at upper edge:", c, e)
            if e:
                (D / f"gridext_{c}.txt").write_text("".join(f"{o}:{URG[r][2].format(f'{URG[r][3][-1] * 1.1 ** j:.8g}')}\n" for r, o in e for j in range(1, 13)))
    else:
        sel = {}
        P = json.loads((R / "task015/predictions.json").read_text())
        for c in CELLS[X]:
            L, sel[c] = [], {o: {} for o in O}
            for o in O:
                for r in RULES[X]:
                    d, col = table(D, c, r, o)
                    b = d.iloc[0]
                    sel[c][o][r] = {"coef": float(b[col]), "tuning_mean": float(b["mean"])}
                    L.append(f"{'O' if X == 'A' else r}:{o}:{URG[r][2].format(f'{b[col]:.10g}')}")
                if X == "A":
                    q, h = P["orderings"][o], int(c[1:])
                    for n, v in (("P", q["predicted_registered"][H.index(h)]), ("U", q["unchanged"]), ("S", q["unchanged"] * h / 50), ("F", q["paper_value"])):
                        sel[c][o][n] = v
                        L.append(f"{n}:{o}:CL:0:{v:.10g}")
                else:
                    t = pd.read_csv(D / "tune_fee.csv", dtype={"kappa": str})
                    b = t[(t.agent_order == o) & (t.form == "SL")].sort_values(["mean", "eta", "kappa"]).iloc[0]
                    sel[c][o]["slices"] = {"route": b.kappa, "n": int(b.eta), "tuning_mean": float(b["mean"])}
                    L.append(f"slices:{o}:SL:{b.kappa}:{int(b.eta)}")
            sel[c]["still_at_upper_edge"] = edges(D, c, RULES[X])
            (D / f"policies_{c}.txt").write_text("\n".join(L) + "\n")
        json.dump(sel, open(D / "selection.json", "w"), indent=1)
        print("still at upper edge:", {c: sel[c]["still_at_upper_edge"] for c in sel})
