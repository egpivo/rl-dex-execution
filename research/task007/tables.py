"""tables.py: Markdown tables for REPORT.md from the committed results."""
import json
from pathlib import Path
from tune import CELLS
H = Path(__file__).resolve().parent / "results"
A, S = json.load(open(H / "analysis.json")), json.load(open(H / "selection.json"))["selected"]
O = {"after": "Agent-last", "before": "Agent-first", "random": "Randomized"}
P = ["prop_5", "prop_10", "prop_25", "fixed_50", "prop_100"]
ci = lambda e: f"{e['d']:+.1f} [{e['path_ci95'][0]:+.1f}, {e['path_ci95'][1]:+.1f}]"
print("identity (mean objective): tuned chi without linear part | beta + alpha*25")
for o in O:
    print("|", O[o], "|", " | ".join(f"{S[n][o]['retuned_mean']['chi']:.0f} / {S[n][o]['full_mean']['chi'] + 25 * S[n][o]['full_mean']['alpha']:.0f} (a {S[n][o]['full_mean']['alpha']:.0f})" for n in P), "|")
for k in ("mean", "J"):
    print("\nregret", k)
    for o in O:
        for m in ("fixed", "proportional", "intercept"):
            print("|", O[o], m, "|", " | ".join(ci(A["cells"][n][o]["regret"][f"{m}_{k}"]) for n in P), "|")
        for m in ("published", "twap", "full_untuned"):
            print("|", O[o], m, "|", " | ".join(ci(A["cells"][n][o]["regret"][f"{m}|{k}"]) for n in P), "|")
    kk = {"mean": "mean", "J": "J_0.25"}[k]
    for o in O:
        z = [A["cells"][n][o]["network_minus"][f"proportional_{k}"][kk] for n in P]
        print("| networks minus proportional", O[o], "|", " | ".join(f"{ci(e)} t[{e['t95'][0]:+.1f}, {e['t95'][1]:+.1f}] {e['reading']}" for e in z), "|")
    r = {g: max((A["cells"][n][o]["regret"][f"proportional_{k}"]["d"], n, o) for n in CELLS for o in O if n.startswith(g)) for g in ("prop", "fixed")}
    print("worst proportional regret", r)
    bad = [(n, o, q) for n in CELLS for o in O for q in ("published", "twap") if A["cells"][n][o]["regret"][f"{q}|{k}"]["path_ci95"][0] <= A["cells"][n][o]["regret"][f"proportional_{k}"]["path_ci95"][1]]
    print("cells where proportional is not clearly ahead of published or TWAP:", bad)
