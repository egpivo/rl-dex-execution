"""tables.py: Markdown tables for REPORT.md from the committed results."""
import json
from collections import Counter
from pathlib import Path
A = json.load(open(Path(__file__).resolve().parent / "results/analysis.json"))
O = {"after": "last", "before": "first", "random": "rand"}
f = lambda e: f"{e['d']:+.1f} [{e['path_ci95'][0]:+.1f}, {e['path_ci95'][1]:+.1f}]" + {"holds": "", "unresolved": " ?", "reversed": " **R**"}[e.get("reading", "holds")]
for t, pair, k in (("Linear lookahead, frozen, mean", "lin_mean-quad_mean", "mean"), ("Linear lookahead, frozen, J_0.25", "lin_J-quad_J", "J_0.25"), ("Linear lookahead, retuned, mean", "linre_mean-quadre_mean", "mean"), ("Linear lookahead, retuned, J_0.25", "linre_J-quadre_J", "J_0.25"),
                   ("Linear lookahead, frozen J rules, CVaR95", "lin_J-quad_J", "cvar95"), ("TWAP, frozen, mean", "twap-quad_mean", "mean"), ("TWAP, frozen J rule, mean", "twap-quad_J", "mean"), ("TWAP, frozen, J_0.25", "twap-quad_J", "J_0.25"), ("TWAP, frozen J rule, CVaR95", "twap-quad_J", "cvar95"), ("TWAP, retuned, mean", "twap-quadre_mean", "mean"), ("TWAP, retuned, J_0.25", "twap-quadre_J", "J_0.25"),
                   ("Frozen minus retuned quadratic, mean", "quad_mean-quadre_mean", "mean"), ("Frozen minus retuned quadratic, J_0.25", "quad_J-quadre_J", "J_0.25")):
    print(f"\n### {t}\n\n| Market | " + " | ".join(O) + " |\n|---|---|---|---|")
    for c, r in A["cells"].items():
        print(f"| {c} | " + " | ".join(f(r[o]["gain"][pair][k]) for o in O) + " |")
    print("\n", dict(Counter(r[o]["gain"][pair][k]["reading"] for r in A["cells"].values() for o in O)))
print("\n### Baseline gain minus constant-30 gain\n")
for pair, k in (("lin_mean-quad_mean", "mean"), ("lin_J-quad_J", "J_0.25"), ("linre_mean-quadre_mean", "mean"), ("linre_J-quadre_J", "J_0.25"), ("twap-quad_mean", "mean"), ("twap-quad_J", "J_0.25"), ("twap-quadre_mean", "mean")):
    print(f"| {pair} {k} | " + " | ".join(f(A["change_from_constant30_to_dynamic"][o][pair][k]) for o in O) + " |")
print("\n### Components, last: twap / quad_mean / lin_mean (pre-fee, fee, gas, drift, forced qty, mean, cvar)\n")
for c in ("base", "const_5", "const_30", "const_100", "low_fees", "gas_0", "gas_10", "arb_0.2"):
    for p in ("twap", "quad_mean", "lin_mean", "quad_J"):
        print(c, p, *(f"{A['cells'][c]['after']['policies'][p][q]:.2f}" for q in ("slippage_ex_fee_bps", "fee_bps", "gas_bps", "drift_bps", "forced_qty", "mean", "cvar95")))
C = A["checks"].values()
print("\nchecks", max(c["reconciliation"] for c in C), min(c["min_completion"] for c in C), sum(c["rows"] for c in C))
