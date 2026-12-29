"""Manuscript table bodies from analysis.json. Usage: latex_tables.py ANALYSIS.json OUTDIR"""
import json, sys
from pathlib import Path

a, out = json.load(open(sys.argv[1])), Path(sys.argv[2])
RUNS = [k for k in a["before"]["policies"] if k.startswith("dqn_s")]
NAME = {"before": "Agent-first", "random": "Randomized", "after": "Agent-last"}
num = lambda v: f"${v:.1f}$".replace("$-0.0$", "$0.0$")
sg = lambda v: "$0.0$" if abs(v) < .05 else f"${v:+.1f}$"
iv = lambda c: f"$[{c[0]:+.1f}, {c[1]:+.1f}]$"

L = []
for key, title in (("d_mean", "Panel A: mean shortfall, DQN minus lookahead"), ("d_cvar95", "Panel B: CVaR$_{95}$, DQN minus lookahead")):
    L.append(rf"\multicolumn{{9}}{{l}}{{\emph{{{title}}}}} \\")
    for o, k in (("before", 16), ("random", 8), ("random", 16), ("after", 16)):
        b = f"lookahead_k{k}"
        t = a[o]["between_training"][b][key]
        label = NAME[o] + (f" ($\\kappa = {k}$)" if o == "random" else "")
        L.append(" & ".join([label, sg(a[o]["edge"]["dqn_original"][b][key])] + [sg(v) for v in sorted(t["runs"])] + [sg(t["mean"]), iv(t["t95"])]) + r" \\")
    if key == "d_mean":
        L.append(r"\midrule")
(out / "t2_retrain.tex").write_text("\n".join(L) + "\n")

L = []
COMP = (("slippage_ex_fee_bps", "Execution price before fees"), ("fee_bps", "Pool fees"), ("gas_bps", "Gas"), ("drift_bps", "Price drift"))
for o in NAME:
    la = a[o]["lookahead_primary"]
    P, B = a[o]["policies"], a[o]["between_training"]
    avg = lambda f: sum(f(P[r]) for r in RUNS) / 5
    L.append(rf"\multicolumn{{6}}{{l}}{{\emph{{{NAME[o]}}}}} \\")
    for c, n in COMP:
        d = B[la]["d_components"][c]
        L.append(" & ".join([n, num(P["twap"]["components"][c]), num(P[la]["components"][c]), num(avg(lambda p: p["components"][c])), sg(d["mean"]), f"${d['min']:+.1f}$ to ${d['max']:+.1f}$"]) + r" \\")
    d = B[la]["d_mean"]
    L.append(" & ".join(["Total shortfall", num(P["twap"]["mean"]), num(P[la]["mean"]), num(avg(lambda p: p["mean"])), sg(d["mean"]), f"${d['min']:+.1f}$ to ${d['max']:+.1f}$"]) + r" \\")
    f = [P[r]["forced_total"] - P[la]["forced_total"] for r in RUNS]
    L.append(" & ".join([r"\quad of which forced purchase", num(P["twap"]["forced_total"]), num(P[la]["forced_total"]), num(avg(lambda p: p["forced_total"])), sg(sum(f) / 5), f"${min(f):+.1f}$ to ${max(f):+.1f}$"]) + r" \\")
    if o != "after":
        L.append(r"\midrule")
(out / "t2_decomp.tex").write_text("\n".join(L) + "\n")

L = []
for o in NAME:
    P, la = a[o]["policies"], a[o]["lookahead_primary"]
    T = a[o]["edge"]
    for i, (p, n) in enumerate([(la, "Lookahead"), ("twap", "TWAP"), ("dqn_original", "DQN, original")] + [(r, f"DQN, seed {r[5:]}") for r in RUNS]):
        d = P[p]
        L.append(" & ".join([NAME[o] if i == 0 else "", n] + [num(d[k]) for k in ("mean", "sd", "p95", "p99", "cvar95")] + [f"${100 * T[p][la]['loss_frequency']:.0f}$" if p in T else "---", num(d["forced_total"]), num(100 * d["forced_qty_mean"]), num(100 * d["forced_over_0.1"])]) + r" \\")
    if o != "after":
        L.append(r"\midrule")
(out / "t2_runs.tex").write_text("\n".join(L) + "\n")
