"""paper.py OUTDIR: manuscript table rows from the committed results."""
import json, sys
from pathlib import Path
A = json.load(open(Path(__file__).resolve().parent / "results/analysis.json"))["cells"]
OUT = Path(sys.argv[1])
O = ("before", "random", "after")
s = lambda x: f"{x:+.1f}" if abs(x) >= .05 else "0.0"
L = []
for title, rows in (("Eight discrete actions", (("TWAP, every step", "twap", 0), ("TWAP, tuned number of purchases", "same", 1), ("Linear urgency", "lin", 1), ("Quadratic urgency", "quad", 1), ("DQN, average of five", "network_average", 0))),
                    ("Any purchase size, cheapest route", (("Equal slices, tuned number", "free", 1), ("Linear urgency", "flin", 1), ("Quadratic urgency", "fquad", 1)))):
    L.append(rf"\multicolumn{{10}}{{l}}{{\emph{{{title}}}}} \\")
    for name, p, two in rows:
        v = []
        for o in O:
            P = A["base"][o]["policies"]
            v += [P[f"{p}_mean" if two else p]["mean"], P[f"{p}_J" if two else p]["cvar95"], P[f"{p}_J" if two else p]["J_0.25"]]
        L.append(f"{name} & " + " & ".join(f"${x:.1f}$" for x in v) + r" \\")
    L.append(r"\midrule")
(OUT / "levels.tex").write_text("\n".join(L[:-1]) + "\n")
M = [("base", "Baseline"), ("const_5", r"Constant fee, $5\bps$"), ("const_30", r"Constant fee, $30\bps$"), ("const_100", r"Constant fee, $100\bps$"), ("low_fees", r"Dynamic, all fee terms $\times 1/6$"), ("a_all_half", r"Fee coefficients $\times 0.5$"), ("a_all_double", r"Fee coefficients $\times 2$"), ("gas_0", "No trader gas"), ("gas_10", r"Trader gas $10\,X$"), ("arb_0.5", r"Arbitrage speed $0.5$"), ("arb_0.2", r"Arbitrage speed $0.2$")]
EXTRA = [("a_own_half", r"$a_{\mathrm{own}} \times 0.5$"), ("a_own_double", r"$a_{\mathrm{own}} \times 2$"), ("a_rival_half", r"$a_{\mathrm{riv}} \times 0.5$"), ("a_rival_double", r"$a_{\mathrm{riv}} \times 2$"), ("a_oracle_half", r"$a_{\mathrm{orc}} \times 0.5$"), ("a_oracle_double", r"$a_{\mathrm{orc}} \times 2$")]


def cell(e):
    t = s(e["d"])
    return f"${t}$" if e["reading"] != "unresolved" else f"$({t})$"


def table(markets, cols):
    return "\n".join(f"{n} & " + " & ".join(cell(A[c][o]["gain"][p][k]) for p, k in cols for o in O) + r" \\" for c, n in markets) + "\n"


P = lambda a, b, t, k: (f"{a}{t}_{k}-{b}{t}_{k}", {"mean": "mean", "J": "J_0.25"}[k])
(OUT / "markets.tex").write_text(table(M, [P("lin", "quad", "re", "mean"), P("same", "quad", "re", "mean"), P("free", "fquad", "re", "mean")]))
for k in ("mean", "J"):
    for t, n in (("re", "retuned"), ("", "frozen")):
        if (k, t) != ("mean", "re"):
            (OUT / f"markets_{k}_{n}.tex").write_text(table(M, [P("lin", "quad", t, k), P("same", "quad", t, k), P("free", "fquad", t, k)]))
(OUT / "markets_extra.tex").write_text(table(EXTRA, [P("lin", "quad", "re", "mean"), P("same", "quad", "re", "mean"), P("free", "fquad", "re", "mean")]))
