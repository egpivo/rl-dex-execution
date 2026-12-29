"""Mean-tail figure. Usage: figures.py ANALYSIS.json OUTDIR"""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

a, out = json.load(open(sys.argv[1])), Path(sys.argv[2])
BLUE, ORANGE, AQUA, MAGENTA, INK, MUTED, GRID = "#257de0", "#f47230", "#00b894", "#b3206e", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6, "axes.axisbelow": True})
T = {"before": "Agent-first", "random": "Randomized", "after": "Agent-last"}
RUNS = [f"dqn_s{s}" for s in (11, 13, 17, 19, 23)]
lam = np.array(a["lambda_grid"])
S = [("original_published", "Published lookahead", ORANGE, "-", "s"), ("original_tuned", "Lookahead, retuned", ORANGE, (0, (4, 2)), "D"),
     ("risk_aware_tuned", "Inventory-aware lookahead", MAGENTA, "-", "^"), ("twap", "TWAP", AQUA, (0, (1, 1)), "v")]
fig, ax = plt.subplots(2, 3, figsize=(9.2, 6.2))
for j, o in enumerate(T):
    R, x, y = a[o], ax[0, j], ax[1, j]
    P = R["policies"]
    name = {"original_published": "lookahead_k16", "twap": "twap", **R["tuned"]}
    for k, l, c, ls, mk in S:
        x.scatter(P[name[k]]["mean"], P[name[k]]["cvar95"], s=52, color=c, marker=mk, edgecolor="white", linewidth=1, facecolor=c if k != "original_tuned" else "white", zorder=3)
        if k == "original_tuned":
            x.scatter(P[name[k]]["mean"], P[name[k]]["cvar95"], s=36, marker=mk, facecolor="white", edgecolor=c, linewidth=1.5, zorder=4)
    x.scatter([P[r]["mean"] for r in RUNS], [P[r]["cvar95"] for r in RUNS], s=26, color=BLUE, alpha=.5, lw=0, zorder=3)
    x.scatter(P["dqn_replicate_average"]["mean"], P["dqn_replicate_average"]["cvar95"], s=62, color=BLUE, edgecolor="white", linewidth=1, zorder=5)
    x.set_title(T[o], fontsize=10, color=INK, loc="left")
    x.set_xlabel("Mean shortfall (bps)")
    ref = np.array(R["curve"]["risk_aware_tuned"]["J"])
    for i, r in enumerate(RUNS):
        y.plot(lam, np.array(R["curve"][r]["J"]) - ref, color=BLUE, lw=.8, alpha=.45, label="DQN, each retraining" if i == 0 else None)
    y.plot(lam, np.array(R["curve"]["dqn_replicate_average"]["J"]) - ref, color=BLUE, lw=2.2, marker="o", markevery=[0], ms=5, label="DQN, average of five")
    for k, l, c, ls, mk in S:
        y.plot(lam, np.array(R["curve"][k]["J"]) - ref, color=c, lw=2, ls=ls, marker=mk, markevery=[0], ms=5, mfc=c if k != "original_tuned" else "white", label=l)
    y.axvline(.25, color=MUTED, lw=.8, ls=(0, (2, 3)))
    y.set_xlim(0, 1); y.set_ylim(-15, 62)
    y.set_xlabel(r"Weight on the tail, $\lambda$")
    if j:
        y.tick_params(labelleft=False)
    x.set_ylim(125, 197)
ax[0, 0].set_ylabel("CVaR$_{95}$ (bps)\nlower is better")
ax[1, 0].set_ylabel("Criterion minus inventory-aware\nlookahead (bps), lower is better")
h, l = ax[1, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(.5, -.07))
fig.tight_layout()
fig.savefig(out / "t3_frontier.png", dpi=200, bbox_inches="tight")
