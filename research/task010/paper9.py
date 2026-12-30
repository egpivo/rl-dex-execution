"""paper9.py OUTDIR: rows of the reorganized main-text tables, from the committed Task 009 and Task 010 results (no new runs)."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
O, OUT = ("before", "random", "after"), Path(sys.argv[1])
N = json.load(open(H.parent / "task009/results/analysis.json"))["cells"]["base"]
W, Q = json.load(open(H / "results/analysis.json"))["cells"], json.load(open(H / "results/paired.json"))
s = lambda x: f"{x:+.1f}" if abs(x) >= .05 else "0.0"
iv = lambda c: "$[{}, {}]$".format(*map(s, c))
B = [("Tuned TWAP", "same"), ("Linear urgency", "lin"), ("Quadratic urgency", "quad")]
F = [("Equal slices", "free"), ("Linear urgency", "flin"), ("Quadratic urgency", "fquad")]
P = lambda o, p: N[o]["policies"][p]


def row(n, p):
    return n + " & " + " & ".join(f"${P(o, p)[k]:.1f}$" for o in O for k in ("mean", "cvar95", "J_0.25")) + r" \\"


L = []
for k, t in (("mean", r"Panel A. Policies tuned or trained for the mean"), ("J", r"Panel B. Policies tuned for $J_{0.25}$")):
    L += [rf"\multicolumn{{10}}{{l}}{{\textbf{{{t}}}}} \\", r"\multicolumn{10}{l}{\emph{Eight actions}} \\"]
    L += [row("TWAP, every step (not tuned)", "twap")] * (k == "mean") + [row(n, f"{p}_{k}") for n, p in B] + [row("DQN, average of five", "network_average")] * (k == "mean")
    L += [r"\multicolumn{10}{l}{\emph{Any purchase size}} \\"] + [row(n, f"{p}_{k}") for n, p in F] + [r"\midrule"]
(OUT / "levels.tex").write_text("\n".join(L[:-1]) + "\n")
C = ("slippage_ex_fee_bps", "fee_bps", "gas_bps", "drift_bps", "mean", "steps_traded")
L = []
for r in (("Tuned TWAP", "same_mean"), ("Linear urgency", "lin_mean"), ("Quadratic urgency", "quad_mean"), ("DQN, average of five", "network_average"), None, ("Equal slices", "free_mean"), ("Linear urgency", "flin_mean"), ("Quadratic urgency", "fquad_mean")):
    L.append(r"\midrule" + "\n" + r"\multicolumn{7}{l}{\emph{Any purchase size}} \\" if r is None else r[0] + " & " + " & ".join(f"${abs(x) if abs(x) < .05 else x:.1f}$" for x in (P("after", r[1])[c] for c in C)) + r" \\")
(OUT / "components.tex").write_text("\n".join(L) + "\n")
L = []
for n, g, r in (("Eight actions", "original", "quad_mean"), ("Ten actions", "split", "quadAS_mean")):
    L.append(rf"\multicolumn{{4}}{{l}}{{\emph{{{n}}}}} \\")
    L.append(r"\quad DQN, average of five & " + " & ".join(f"${W[o]['groups'][g]['mean']:.1f}$" for o in O) + r" \\")
    L.append(r"\quad Quadratic urgency & " + " & ".join(f"${W[o]['policies'][r]['mean']:.1f}$" for o in O) + r" \\")
    z = [W[o]["d"][f"{g}-{r}"]["mean"] for o in O]
    L.append(r"\quad Difference & " + " & ".join((f"$\\mathbf{{{s(v['d'])}}}$ " if v["reading"] != "unresolved" else f"${s(v['d'])}$ ") + iv(v["run_ci95"]) for v in z) + r" \\")
    L.append(r"\midrule")
L += [r"\emph{Quadratic urgency, any size} & " + " & ".join(f"${W[o]['policies']['fquad_mean']['mean']:.1f}$" for o in O) + r" \\", r"\emph{Equal slices} & " + " & ".join(f"${W[o]['policies']['free_mean']['mean']:.1f}$" for o in O) + r" \\"]
(OUT / "learning.tex").write_text("\n".join(L) + "\n")
L = []
for k, kn in (("mean", "Mean"), ("cvar95", "CVaR$_{95}$")):
    L.append(rf"\multicolumn{{4}}{{l}}{{\textbf{{{kn}}}}} \\")
    for sel, note in (("", "50"), ("_mean", "2{,}000")):
        for a, n in (("split", "Ten actions"), ("sizes", "Fifteen sizes")):
            z = [Q[f"{o}|{a}{sel}-original|{k}"] for o in O]
            L.append(f"{n}, ${note}$ paths & " + " & ".join(f"${s(v['d'])}$" for v in z) + r" \\")
            for lab, key in (("paired", "paired_ci95"), ("Welch", "welch_ci95")):
                L.append(rf"\quad {lab} & " + " & ".join(iv(v[key]) for v in z) + r" \\")
    L.append(r"\midrule")
(OUT / "paired.tex").write_text("\n".join(L[:-1]) + "\n")
