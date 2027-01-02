"""Exploratory figure: advantage against fee response, from stored results only. figure.py OUT_PREFIX. Rules: PROTOCOL_B_OBSERVED_FEE.md."""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parents[1]
SRC = [("task011", {-2: "neg_double", -1: "neg_one", -.5: "neg_half"}, "D", "#eb6834", "Experiment 2 (reversed response)"),
       ("task009", {0: "const_30", .5: "a_all_half", 1: "base", 2: "a_all_double"}, "o", "#2a78d6", "Experiment 1")]
OFF = {"before": -.09, "random": 0, "after": .09}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
fig, ax = plt.subplots(2, 3, figsize=(7.2, 4.6), sharex=True, sharey="row")
out = []
for t, cells, mk, col, lab in SRC:
    A = json.load(open(R / t / "results/analysis.json"))["cells"]
    for x, c in cells.items():
        for j, o in enumerate(OFF):
            for i, k in enumerate(("linre_mean-quadre_mean", "samere_mean-quadre_mean")):
                g = A[c][o]["gain"][k]["mean"]
                lo, hi = g["path_ci95"]
                ax[i, j].errorbar(x, g["d"], [[g["d"] - lo], [hi - g["d"]]], fmt=mk, ms=5, color=col, ecolor=col, elinewidth=1.2, label=lab if x in (-2, 0) else None)
                out.append([t, c, x, o, k, g["d"], lo, hi])
for a in ax.flat:
    a.axhline(0, color="#898781", lw=.8)
    a.grid(axis="y", color="#e1e0d9", lw=.6); a.set_axisbelow(True)
    a.set_xticks([-2, -1, 0, 1, 2])
for j, n in enumerate(("Agent-first", "Randomized", "Agent-last")):
    ax[0, j].set_title(n, fontsize=9); ax[1, j].set_xlabel("Multiple of the fee coefficients")
ax[0, 0].set_ylabel("Linear urgency minus\nquadratic urgency (bps)"); ax[1, 0].set_ylabel("Tuned TWAP minus\nquadratic urgency (bps)")
h, l = ax[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=2, frameon=False)
fig.tight_layout(rect=(0, 0, 1, .94))
fig.savefig(sys.argv[1] + ".pdf"); fig.savefig(sys.argv[1] + ".png", dpi=170)
json.dump(out, open(sys.argv[1] + ".json", "w"), indent=0)
