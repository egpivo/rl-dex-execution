"""figure.py ANALYSIS.json OUT.png: share of the order left, by form of the added charge (rules tuned for J_0.25)."""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

a = json.load(open(sys.argv[1]))
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6, "axes.axisbelow": True})
F = [("LI", r"Linear, $1/\ell$ (published form)", "#f47230", "-"), ("LW", r"Linear, $w(\ell)$", "#00b894", (0, (1, 1))),
     ("QI", r"Quadratic, $1/\ell$", "#257de0", "-"), ("QW", r"Quadratic, $w(\ell)$", "#b3206e", (0, (4, 2)))]
fig, ax = plt.subplots(1, 3, figsize=(9.2, 3), sharey=True)
for x, (o, t) in zip(ax, (("before", "Agent-first"), ("random", "Randomized"), ("after", "Agent-last"))):
    for f, l, c, s in F:
        x.plot(range(50), a[o]["policies"][f"{f}_J"]["remaining"], color=c, ls=s, lw=2, label=l)
    x.set_title(t, fontsize=10, color=INK, loc="left")
    x.set_xlabel("Step")
    x.set_xlim(0, 49); x.set_ylim(0, 1.02)
ax[0].set_ylabel("Average share of order left")
fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False, fontsize=8, bbox_to_anchor=(.5, -.07))
fig.tight_layout()
fig.savefig(sys.argv[2], dpi=200, bbox_inches="tight")
