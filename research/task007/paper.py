"""paper.py OUTDIR: LaTeX rows and the order-size figure, from the committed results."""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

H, out = Path(__file__).resolve().parent / "results", Path(sys.argv[1])
A, S = json.load(open(H / "analysis.json")), json.load(open(H / "selection.json"))["selected"]
O = [("before", "Agent-first"), ("random", "Randomized"), ("after", "Agent-last")]
P = ["prop_5", "prop_10", "prop_25", "fixed_50", "prop_100"]
G = ["fixed_5", "fixed_10", "fixed_25", "fixed_50", "fixed_100"]
X = ["0.5", "1", "2.5", "5", "10"]
sg = lambda v: f"${v:+.1f}$" if round(v, 1) else "$0.0$"
iv = lambda c: "$[" + ", ".join(f"{z:+.1f}" if round(z, 1) else "0.0" for z in c) + "]$"
write = lambda n, r: (out / n).write_text("\n".join(r) + "\n")
head = lambda i, n, k: ("\\midrule\n" if i else "") + f"\\multicolumn{{{k}}}{{l}}{{\\emph{{{n}}}}} \\\\"

r = []
for i, (o, n) in enumerate(O):
    s = [S[c][o] for c in P]
    r += [head(i, n, 6),
          r"$\chi$, linear cost omitted & " + " & ".join(f"${z['retuned_mean']['chi']:.0f}$" for z in s) + r" \\",
          r"$\alpha$ with linear cost & " + " & ".join(f"${z['full_mean']['alpha']:.0f}$" for z in s) + r" \\",
          r"$\chi$ with linear cost & " + " & ".join(f"${z['full_mean']['chi']:.0f}$" for z in s) + r" \\",
          r"Implied by Eq.~\eqref{eq:absorb} & " + " & ".join(f"${z['full_mean']['chi'] + 25 * z['full_mean']['alpha']:.0f}$" for z in s) + r" \\"]
write("coef.tex", r)

r = []
for k, lab, cells, gas in (("mean", "Mean", P, "gas scaled with the order"), ("J", "$J_{0.25}$", P, "gas scaled with the order"), ("mean", "Mean", G, "fixed gas"), ("J", "$J_{0.25}$", G, "fixed gas")):
    r.append(head(len(r), f"{lab}, {gas}", 7))
    for o, n in O:
        for m, l in ((f"proportional_{k}", "Proportional"), (f"fixed_{k}", "Fixed"), (f"published|{k}", "Lookahead"), (f"twap|{k}", "TWAP")):
            e = [A["cells"][c][o]["regret"][m] for c in cells]
            r.append(f"{n if l == 'Proportional' else ''} & {l} & " + " & ".join(sg(z["d"]) + (" " + iv(z["path_ci95"]) if l == "Proportional" else "") for z in e) + r" \\")
write("size.tex", r)

r = []
for i, (o, n) in enumerate(O):
    r.append(head(i, n, 7))
    for k, q, l in (("mean", "quadratic_mean", "Mean, mean-tuned rule"), ("J_0.25", "quadratic_J", r"$J_{0.25}$, $J_{0.25}$-tuned rule"), ("cvar95", "quadratic_J", r"CVaR$_{95}$, $J_{0.25}$-tuned rule")):
        c = []
        for s in ("S1", "S2"):
            z = A["cells"][s][o]["network_minus"][q][k]
            v = sg(z["d"])
            c += [v if z["reading"] == "unresolved" else "$\\mathbf{" + v.strip("$") + "}$", iv(z["t95"]), iv(z["path_ci95"])]
        r.append(f"{l} & " + " & ".join(c) + r" \\")
write("mixture.tex", r)
for o, n in O:
    for s in ("S1", "S2"):
        print(n, s, "J-tuned rule minus TWAP", {k: (round(-A["cells"][s][o]["regret"]["twap-quadratic_J"][k]["d"], 2), [round(-v, 2) for v in A["cells"][s][o]["regret"]["twap-quadratic_J"][k]["path_ci95"][::-1]]) for k in ("mean", "cvar95")})
    m = A["mixture_change"][o]
    print("  S2-S1 level", {p: {k: round(m["level"][p][k]["d"], 1) for k in ("mean", "cvar95")} for p in ("quadratic_mean", "quadratic_J", "network_average")}, "gap change", {q: m["network_minus"][q]["cvar95"] for q in ("quadratic_mean", "quadratic_J")})

INK, MUTED = "#191919", "#666666"
L = [("proportional_{}", "Quadratic urgency, coefficient scaled with order size", "#2a78d6", "o", "-"), ("fixed_{}", "Quadratic urgency, fixed coefficient", "#eb6834", "D", "-"), ("published|{}", "Lookahead", "#1baf7a", "s", "--"), ("twap|{}", "TWAP", "#4a3aa7", "^", ":")]
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e4e4e4", "grid.linewidth": .6, "axes.axisbelow": True})
fig, ax = plt.subplots(2, 3, figsize=(9.2, 5.2), sharey=True, sharex=True)
for i, (k, lab) in enumerate((("mean", "Mean shortfall"), ("J", r"Criterion $J_{0.25}$"))):
    for j, (o, n) in enumerate(O):
        x = ax[i, j]
        x.axhline(0, color=INK, lw=1)
        for m, l, c, mk, ls in L:
            x.plot(range(5), [A["cells"][z][o]["regret"][m.format(k)]["d"] for z in P], color=c, lw=2, ls=ls, marker=mk, ms=6, mec="white", mew=1, label=l, clip_on=False, zorder=4 if m[0] == "p" and "l_" in m else 3)
        x.set_xticks(range(5), [z + "%" for z in X])
        if not i: x.set_title(n, fontsize=10, color=INK, loc="left")
        if i and j == 1: x.set_xlabel("Order size as a share of one pool's initial reserve")
    ax[i, 0].set_ylabel(f"{lab}\nabove retuned rule (bps)")
fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False, fontsize=8.5, bbox_to_anchor=(.5, -.07))
fig.tight_layout()
fig.savefig(out / "t7_size.png", dpi=200, bbox_inches="tight")
