"""paper.py OUTDIR: manuscript table rows from results/analysis.json."""
import json, sys
from pathlib import Path
A = json.load(open(Path(__file__).resolve().parent / "results/analysis.json"))["cells"]
Q = json.load(open(Path(__file__).resolve().parent / "results/paired.json"))
OUT, O = Path(sys.argv[1]), ("before", "random", "after")
s = lambda x: f"{x:+.1f}" if abs(x) >= .05 else "0.0"
R = [("DQN, eight actions", "original"), ("DQN, ten actions", "split"), ("DQN, fifteen sizes", "sizes"), None,
     ("Quadratic urgency, eight actions", "quad_mean"), ("Quadratic urgency, ten actions", "quadAS_mean"), ("Quadratic urgency, free sizes", "fquad_mean"), ("Linear urgency, free sizes", "flin_mean"), ("Equal slices", "free_mean")]
L = []
for r in R:
    if r is None:
        L.append(r"\midrule"); continue
    c = [A[o]["groups"].get(r[1]) or A[o]["policies"][r[1]] for o in O]
    L.append(r[0] + " & " + " & ".join(f"${x[k]:.1f}$" for k in ("mean", "cvar95") for x in c) + r" \\")
(OUT / "wider.tex").write_text("\n".join(L) + "\n")


def cell(z, ok=True):
    d = s(z["d"])
    d = f"$\\mathbf{{{d}}}$" if z["reading"] != "unresolved" and ok else f"${d}$"
    return d + " $[{}, {}]$".format(*(s(v) for v in z["run_ci95"]))


ROW = [("Ten actions", "split", "quadAS_mean", "quadratic urgency, ten actions"), ("Fifteen sizes", "sizes", "quadAZ_mean", "quadratic urgency, fifteen sizes")]
half = {}
for k in ("mean", "cvar95", "J_0.25"):
    L = []
    for sel, note in (("", "50"), ("_mean", "2{,}000")):
        for n, a, own, ownname in ROW:
            L.append(rf"\multicolumn{{4}}{{l}}{{\emph{{{n}, checkpoint chosen on ${note}$ paths, minus}}}} \\")
            for b, m in (("original", "DQN, eight actions"), (own, ownname), ("fquad_mean", "quadratic urgency, free sizes"), ("flin_mean", "linear urgency, free sizes"), ("free_mean", "equal slices")):
                if f"{a}{sel}-{b}" in A["after"]["d"]:
                    z = [A[o]["d"][f"{a}{sel}-{b}"][k] for o in O]
                    half[k] = max(half.get(k, 0), *((v["path_ci95"][1] - v["path_ci95"][0]) / 2 for v in z))
                    L.append(f"\\quad {m} & " + " & ".join(cell(v, b != "original" or Q[f"{o}|{a}{sel}-{b}|{k}"]["all_exclude_zero"]) for o, v in zip(O, z)) + r" \\")
    (OUT / f"wider_{k}.tex").write_text("\n".join(L) + "\n")
print("largest path half-width", half)
