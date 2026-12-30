"""tables.py: readable tables from results/analysis.json"""
import json
from pathlib import Path
A = json.load(open(Path(__file__).parent / "results/analysis.json"))
O, K = ("before", "random", "after"), ("mean", "cvar95", "J_0.25")
print(json.dumps(A["checks"], indent=1))
print("\nLEVELS  first | random | last: mean cvar95 J")
P = [("group", g) for g in ("original", "split", "sizes", "split_mean", "split_J", "sizes_mean", "sizes_J")] + [("rule", r) for r in ("twap", "quad_mean", "quad_J", "quadAS_mean", "quadAS_J", "quadAZ_mean", "quadAZ_J", "fquad_mean", "fquad_J", "linAS_mean", "linAZ_mean", "flin_mean", "flin_J", "same_mean", "free_mean", "free_J")]
for t, n in P:
    v = [A["cells"][o]["groups" if t == "group" else "policies"][n] for o in O]
    print(f"{n:12s}", " | ".join(" ".join(f"{x[k]:6.1f}" for k in K) for x in v), "| steps, gas, forced% last:", f"{v[2]['steps_traded']:.1f} {v[2]['gas_bps']:.1f} {100 * v[2]['forced_qty']:.2f}")
print("\nDIFFERENCES (first policy minus second; negative favours the first), path interval, run interval")
for k in K:
    print("\n" + k)
    for p in ("sizes-original", "sizes-fquad_mean", "sizes-free_mean", "sizes-flin_mean", "sizes-quadAZ_mean", "sizes-split", "split-original", "split-fquad_mean", "split-free_mean", "split-flin_mean", "split-quadAS_mean", "original-quad_mean", "sizes_mean-sizes", "sizes_mean-fquad_mean", "sizes_mean-free_mean", "split_mean-split", "split_mean-fquad_mean", "split_mean-free_mean", "split_mean-flin_mean",
              "sizes-fquad_J", "sizes-free_J", "split-fquad_J", "split-free_J", "sizes_J-fquad_J", "sizes_J-free_J", "split_J-fquad_J", "split_J-free_J"):
        print(f"{p:24s}", " | ".join("{:+6.1f} [{:+.1f},{:+.1f}] [{:+.1f},{:+.1f}] {:10s}".format(z["d"], *z["path_ci95"], *z["run_ci95"], z["reading"]) for z in (A["cells"][o]["d"][p][k] for o in O)))
print("\nRUNS, mean / cvar95")
for g in ("dqn", "split", "sizes"):
    for o in O:
        print(g, o, " ".join("{mean:.1f}/{cvar95:.1f}".format(**A["cells"][o]["policies"][f"{g}_s{s}"]) for s in (11, 13, 17, 19, 23)))
print("\nCOMPONENTS agent-last: slippage fee gas drift")
for t, n in P:
    v = A["cells"]["after"]["groups" if t == "group" else "policies"][n]
    print(f"{n:12s}", *(f"{v[c]:7.1f}" for c in ("slippage_ex_fee_bps", "fee_bps", "gas_bps", "drift_bps")))
