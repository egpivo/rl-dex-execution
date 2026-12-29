"""paper.py OUTDIR: LaTeX rows and the benchmark figure, from the committed results of Tasks 005A and 006."""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

H, out = Path(__file__).resolve().parent, Path(sys.argv[1])
A = json.load(open(H.parent / "task005a/results/analysis.json"))
R = json.load(open(H / "results/analysis.json"))
O = [("before", "Agent-first"), ("random", "Randomized"), ("after", "Agent-last")]
sg = lambda v: f"${v:+.1f}$" if round(v, 1) else "$0.0$"
iv = lambda c: f"$[{c[0]:+.1f}, {c[1]:+.1f}]$"
F = [("LI", r"Linear, $1/\ell$ (original form)"), ("LW", r"Linear, $w(\ell)$"), ("QW", r"Quadratic, $w(\ell)$ (Eq.~\eqref{eq:riskterm})"), ("QI", r"Quadratic, $1/\ell$ (Eq.~\eqref{eq:bestrule})")]
rows = []
for f, n in F:
    p = {o: A[o]["policies"][f"{f}_J"] for o, _ in O}
    rows.append(f"{n} & ${p['after']['mean']:.1f}$ & ${p['after']['cvar95']:.1f}$ & ${p['after']['J_0.25']:.1f}$ & ${p['before']['J_0.25']:.1f}$ & ${p['random']['J_0.25']:.1f}$ & ${100 * (1 - p['after']['remaining'][25]):.0f}\\%$ \\\\")
(out / "forms.tex").write_text("\n".join(rows) + "\n")
rows = []
for i, (o, n) in enumerate(O):
    rows.append(("\\midrule\n" if i else "") + f"\\multicolumn{{7}}{{l}}{{\\emph{{{n}}}}} \\\\")
    for q, k, l in (("published", "mean", r"Mean, lookahead ($\kappa = 16$)"), ("QI_mean", "mean", "Mean, quadratic urgency"), ("published", "J_0.25", r"$J_{0.25}$, lookahead ($\kappa = 16$)"), ("QI_J", "J_0.25", "$J_{0.25}$, quadratic urgency")):
        c = []
        for s in ("S0", "S1"):
            r = R[s][o]["average_minus_rule"][q][k]
            v = sg(r["d"])
            c += [v if r["reading"] == "unresolved" else "$\\mathbf{" + v.strip("$") + "}$", iv(r["t95"]), iv(r["path_ci95"])]
        rows.append(f"{l} & " + " & ".join(c) + " \\\\")
(out / "bestrule.tex").write_text("\n".join(rows) + "\n")

V = json.load(open(H / "results/rules_vs.json"))
rows = []
for i, (o, n) in enumerate(O):
    rows.append(("\\midrule\n" if i else "") + f"\\multicolumn{{5}}{{l}}{{\\emph{{{n}}}}} \\\\")
    for q, l in (("published", r"Lookahead ($\kappa = 16$)"), ("QI_mean", "Quadratic, mean"), ("QI_J", r"Quadratic, $J_{0.25}$"), ("average_network", "DQN, average of five")):
        rows.append(f"{l} & " + " & ".join(f"{sg(V[s][o][q + '-twap'][k]['d'])} {iv(V[s][o][q + '-twap'][k]['path_ci95'])}" for s in ("S0", "S1") for k in ("mean", "cvar95")) + " \\\\")
(out / "twap.tex").write_text("\n".join(rows) + "\n")

INK, MUTED, GRID, BLUE, ORANGE = "#191919", "#666666", "#e4e4e4", "#257de0", "#f47230"
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
                     "axes.grid": True, "axes.grid.axis": "x", "grid.color": GRID, "grid.linewidth": .6, "axes.axisbelow": True})
fig, ax = plt.subplots(2, 3, figsize=(9.2, 4.6), sharey=True, sharex="row")
for i, (k, best, lab) in enumerate((("mean", "QI_mean", "Mean shortfall"), ("J_0.25", "QI_J", r"Mean–tail criterion $J_{0.25}$"))):
    for j, (o, n) in enumerate(O):
        x = ax[i, j]
        x.axvline(0, color=INK, lw=1)
        for y, q in enumerate(("published", "t3_aware", best)):
            for s, c, d, m, l in (("S0", BLUE, -.16, "o", "Volatility 0.5 (design)"), ("S1", ORANGE, .16, "D", "Volatility 0.68 (transfer)")):
                r = R[s][o]["average_minus_rule"][q][k]
                x.plot(r["t95"], [y + d] * 2, color=c, lw=2, solid_capstyle="round", zorder=2)
                x.scatter(r["runs"], [y + d] * 5, s=13, color=c, alpha=.45, lw=0, zorder=3)
                x.scatter(r["d"], y + d, s=46, marker=m, color=c, edgecolor="white", linewidth=1, zorder=4, label=l if y == 0 else None)
        x.set_yticks(range(3), ["Lookahead", "Inventory-aware\nlookahead", "Quadratic-urgency\nlookahead"])
        x.set_ylim(2.5, -.5)
        x.tick_params(left=False)
        if i == 0:
            x.set_title(n, fontsize=10, color=INK, loc="left")
        if j == 1:
            x.set_xlabel(f"{lab}: DQN minus rule (bps); negative favors the DQN")
fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False, fontsize=8.5, bbox_to_anchor=(.5, -.05))
fig.tight_layout()
fig.savefig(out / "t6_benchmarks.png", dpi=200, bbox_inches="tight")
