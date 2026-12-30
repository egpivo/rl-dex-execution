"""paired.py: network-against-network comparisons with paired (by training seed) and Welch intervals -> results/paired.json"""
import json
from pathlib import Path
from statistics import mean, stdev
H = Path(__file__).resolve().parent
A = json.load(open(H / "results/analysis.json"))["cells"]
S, T4 = (11, 13, 17, 19, 23), 2.7764451051977987


def name(g, s):
    a, _, k = g.partition("_")
    return f"dqn_s{s}" if g == "original" else f"{a}_s{s}" + (f"_{k}" if k else "")


def excl(*i):
    return all(x[0] > 0 for x in i) or all(x[1] < 0 for x in i)


out = {}
for o in A:
    for pair, z in A[o]["d"].items():
        a, b = pair.split("-")
        if b not in ("original", "split", "sizes"):
            continue
        for k, v in z.items():
            d = [A[o]["policies"][name(a, s)][k] - A[o]["policies"][name(b, s)][k] for s in S]
            m, h = mean(d), T4 * stdev(d) / 5 ** .5
            assert abs(m - v["d"]) < 1e-9
            out[f"{o}|{pair}|{k}"] = {"by_seed": d, "d": m, "paired_ci95": [m - h, m + h], "welch_ci95": v["run_ci95"], "path_ci95": v["path_ci95"],
                                     "same_runs": a.split("_")[0] == b, "all_exclude_zero": excl([m - h, m + h], v["run_ci95"], v["path_ci95"])}
json.dump(out, open(H / "results/paired.json", "w"), indent=1)
if __name__ == "__main__":
    for k, v in out.items():
        w = excl(v["welch_ci95"], v["path_ci95"])
        p = excl(v["paired_ci95"], v["path_ci95"])
        if w != p:
            print("reading differs:", k, {q: [round(x, 1) for x in v[q]] for q in ("paired_ci95", "welch_ci95")}, round(v["d"], 1))
