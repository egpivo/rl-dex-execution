"""The purchase that solves the Bellman equation with linear impact (Proposition 2). No data. Usage: fig_bellman.py OUT.pdf"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
INK, MUTED, GRID = "#191919", "#5c5c5c", "#e4e4e4"
LOOK, QUAD = "#eb6834", "#4a3aa7"
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "mathtext.fontset": "stixsans", "pdf.fonttype": 42,
    "font.size": 8, "axes.titlesize": 8.5, "axes.titlelocation": "left", "axes.edgecolor": "#b5b5b5", "axes.linewidth": .6, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "xtick.major.width": .6,
    "ytick.major.width": .6, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .5,
    "axes.axisbelow": True, "lines.linewidth": 1.6})
al, be, l = 30., 500., 9           # bps; nine steps after this one
u = np.linspace(0, .06, 200)
now = lambda a: a + 2 * be * u
later = lambda r: al + 2 * be * (r - u) / l
best = lambda r, a: r / (l + 1) + l / (l + 1) * (al - a) / (2 * be)
DASH = (0, (4, 2))
fig, (p, q) = plt.subplots(1, 2, figsize=(6.27, 2.55), sharey=True)
lab = lambda ax, x, y, s, c, **k: ax.text(100 * x, y, s, color=c, fontsize=7.5, **k)
for ax in (p, q):
    ax.plot(100 * u, now(al), color=INK); ax.set_xlim(0, 6); ax.set_ylim(0, 95); ax.set_xlabel("Bought now (% of the order)")
def dot(ax, x, y, c=QUAD):
    ax.plot([100 * x] * 2, [0, y], color=c, lw=.8, ls=(0, (1, 1.5))); ax.plot(100 * x, y, "o", ms=5, color=c, mec="white", mew=.8, zorder=5)
p.set_title("(a) More inventory left"); p.set_ylabel("Marginal cost (bps)")
p.plot(100 * u, later(.2), color=QUAD); p.plot(100 * u, later(.4), color=QUAD, ls=DASH); p.axhline(50, color=LOOK, lw=1.3)
for r in (.2, .4): dot(p, best(r, al), al + 2 * be * best(r, al))
lab(p, .0005, 77, "buying later, 40% left", QUAD); lab(p, .0455, 53, "linear charge", LOOK)
lab(p, .0415, 38, "buying later, 20% left", QUAD); lab(p, .0490, 85, "buying now", INK, ha="right", va="center")
q.set_title("(b) A cheaper quote")
q.plot(100 * u, later(.2), color=QUAD); q.plot(100 * u, now(al - 15), color=INK, ls=DASH)
for a in (al, al - 15): dot(q, best(.2, a), a + 2 * be * best(.2, a))
lab(q, .0005, 56, "buying later, 20% left", QUAD); lab(q, .0490, 85, "buying now", INK, ha="right", va="center"); lab(q, .0425, 38, "buying now,\ncheaper quote", INK, va="top")
fig.tight_layout(w_pad=1.5)
fig.savefig(sys.argv[1], bbox_inches="tight", pad_inches=.02, metadata={"CreationDate": None})
