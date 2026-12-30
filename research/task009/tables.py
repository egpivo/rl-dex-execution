"""tables.py: Markdown tables for REPORT.md from the committed results."""
import json
from collections import Counter
from pathlib import Path
A = json.load(open(Path(__file__).resolve().parent / "results/analysis.json"))
O = {"after": "last", "before": "first", "random": "random"}
f = lambda e: f"{e['d']:+.1f} [{e['path_ci95'][0]:+.1f}, {e['path_ci95'][1]:+.1f}]" + {"holds": "", "unresolved": " ?", "reversed": " **R**"}[e["reading"]]
K = {"mean": "mean", "J": "J_0.25"}
print("### Baseline levels: mean, CVaR95, J | pre-fee, fee, gas, steps traded, forced\n")
for o in O:
    P = A["cells"]["base"][o]["policies"]
    for p in ("twap", "same_mean", "same_J", "free_mean", "free_J", "published", "lin_mean", "quad_mean", "quad_J", "network_average", "flin_mean", "flin_J", "fquad_mean", "fquad_J"):
        z = P[p]
        print(f"| {O[o]} | {p} | " + " | ".join(f"{z[k]:.1f}" for k in ("mean", "cvar95", "J_0.25", "slippage_ex_fee_bps", "fee_bps", "gas_bps", "steps_traded")) + f" | {z['forced_qty']:.3f} |")
print("\n### Baseline gains\n")
for p in A["cells"]["base"]["after"]["gain"]:
    if "re_" in p:
        continue
    for k in ("mean", "J_0.25", "cvar95"):
        z = [A["cells"]["base"][o]["gain"][p][k] for o in O]
        print(f"| {p} | {k} | " + " | ".join(f(e) + (f" t[{e['t95'][0]:+.1f}, {e['t95'][1]:+.1f}]" if "t95" in e else "") for e in z) + " |")
for a, b in (("free", "quad"), ("free", "fquad"), ("flin", "fquad"), ("same", "quad")):
    for t in ("", "re"):
        for k in K:
            p = f"{a}{t}_{k}-{b}{t}_{k}"
            print(f"\n### {p} on {K[k]}\n\n| Market | " + " | ".join(O.values()) + " |\n|---|---|---|---|")
            for c, r in A["cells"].items():
                print(f"| {c} | " + " | ".join(f(r[o]["gain"][p][K[k]]) for o in O) + " |")
            print("\n", dict(Counter(r[o]["gain"][p][K[k]]["reading"] for r in A["cells"].values() for o in O)))
C = A["checks"].values()
print("\nchecks", max(c["reconciliation"] for c in C), min(c["min_completion"] for c in C), sum(c["rows"] for c in C), max(c.get("replay_gap", 0) for c in C))
