"""Manuscript table rows. Usage: latex_tables.py ANALYSIS.json"""
import json, sys
a = json.load(open(sys.argv[1]))
T = {"before": "Agent-first", "random": "Randomized", "after": "Agent-last"}
A, RUNS = "dqn_replicate_average", [f"dqn_s{s}" for s in (11, 13, 17, 19, 23)]
f = lambda v, d=1: f"${v:.{d}f}$"
s = lambda v: f"${v:+.1f}$"
iv = lambda c: f"$[{c[0]:+.1f}, {c[1]:+.1f}]$"
print("% levels")
for o, t in T.items():
    R = a[o]; P, B = R["policies"], R["between_training"]
    print(rf"\multicolumn{{9}}{{l}}{{\emph{{{t}}}}} \\")
    for lab, p in (("Lookahead, published", "lookahead_k16"), ("Lookahead, retuned", R["tuned"]["original_tuned"]), ("Inventory-aware lookahead", R["tuned"]["risk_aware_tuned"]), ("TWAP", "twap"), ("DQN, original", "dqn_original")):
        q = P[p]
        print(" & ".join([lab, *(f(q[k]) for k in ("mean", "sd", "p95", "cvar95", "J_0.25")), f(q["exposure_m"], 2), f(100 * q["forced_qty_mean"]), f(q["forced_total"])]), r"\\")
    print(" & ".join(["DQN, average of five", *(f(B[k]["mean"]) for k in ("mean", "sd", "p95", "cvar95", "J_0.25")), f(B["exposure_m"]["mean"], 2), f(100 * B["forced_qty_mean"]["mean"]), f(B["forced_total"]["mean"])]), r"\\")
print("% differences")
for title, key in (("Mean", "0"), (r"$J_{0.25}$ (primary)", "0.25"), (r"CVaR$_{95}$", "1")):
    print(rf"\multicolumn{{9}}{{l}}{{\emph{{{title}}}}} \\")
    for o, t in T.items():
        q = a[o]["vs"]["risk_aware_tuned"][A]["J"][key]; b = q["between_training"]
        print(" & ".join([t, *(s(v) for v in sorted(b["runs"])), s(q["d"]), iv(b["t95"]), iv(q["path_ci95"])]), r"\\")
print("% components")
for o, t in T.items():
    for b in ("original_published", "risk_aware_tuned"):
        d = a[o]["vs"][b][A]["d_components_between"]
        print(t, b, {k: (round(v["mean"], 1), round(v["min"], 1), round(v["max"], 1)) for k, v in d.items()})
