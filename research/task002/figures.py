"""Manuscript figures from analysis.json. Usage: figures.py ANALYSIS.json OUTDIR"""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

a, out = json.load(open(sys.argv[1])), Path(sys.argv[2])
BLUE, ORANGE, AQUA, INK, MUTED, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6, "axes.axisbelow": True})
T = {"before": "Agent-first", "random": "Randomized", "after": "Agent-last"}
RUNS = [k for k in a["before"]["policies"] if k.startswith("dqn_s")]
lam = np.array(a["lambda_grid"])


def save(fig, name):
    fig.savefig(out / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(out / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


# 1. criterion relative to lookahead
fig, ax = plt.subplots(1, 3, figsize=(9.2, 3.1), sharey=True)
for x, o in zip(ax, T):
    R = a[o]["preference"]["regions"]
    d = lambda p, q="dqn": np.array(R[p]["J"][q]) - np.array(R[p]["J"]["lookahead"])
    x.axhline(0, color=ORANGE, lw=2, label="Lookahead (reference)")
    for i, r in enumerate(RUNS):
        x.plot(lam, d(r), color=BLUE, lw=.8, alpha=.45, label="DQN, each retraining" if i == 0 else None)
    x.plot(lam, d("dqn_replicate_average"), color=BLUE, lw=2.2, label="DQN, average of five")
    x.plot(lam, d("dqn_original"), color=BLUE, lw=1.6, ls=(0, (4, 2)), label="DQN, original network")
    x.plot(lam, d("dqn_original", "twap"), color=AQUA, lw=2, ls=(0, (1, 1)), label="TWAP")
    x.set_title(T[o], fontsize=10, color=INK, loc="left")
    x.set_xlabel(r"Weight on the tail, $\lambda$")
    x.set_xlim(0, 1)
ax[0].set_ylabel("Criterion minus lookahead (bps)\nlower is better")
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=5, frameon=False, fontsize=8, bbox_to_anchor=(.5, -.1))
fig.tight_layout()
save(fig, "t2_preference")

# 2. inventory trajectories
fig, ax = plt.subplots(1, 3, figsize=(9.2, 3.1), sharey=True)
t = np.arange(50)
for x, o in zip(ax, T):
    I = a[o]["inventory"]
    x.plot(t, 100 * (1 - t / 50), color=MUTED, lw=1, ls=(0, (4, 3)), label="Uniform schedule")
    x.fill_between(t, 100 * np.mean([I[r]["p10_remaining"] for r in RUNS], 0), 100 * np.mean([I[r]["p90_remaining"] for r in RUNS], 0), color=BLUE, alpha=.15, lw=0, label="DQN, 10th to 90th percentile")
    x.plot(t, 100 * np.mean([I[r]["mean_remaining"] for r in RUNS], 0), color=BLUE, lw=2.2, label="DQN, average of five")
    x.plot(t, 100 * np.array(I[a[o]["lookahead_primary"]]["mean_remaining"]), color=ORANGE, lw=2, label="Lookahead")
    x.plot(t, 100 * np.array(I["twap"]["mean_remaining"]), color=AQUA, lw=2, ls=(0, (1, 1)), label="TWAP")
    x.set_title(T[o], fontsize=10, color=INK, loc="left")
    x.set_xlabel("Step")
    x.set_xlim(0, 49); x.set_ylim(0, 100)
ax[0].set_ylabel("Order still to buy (%)")
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=5, frameon=False, fontsize=8, bbox_to_anchor=(.5, -.1))
fig.tight_layout()
save(fig, "t2_inventory")
