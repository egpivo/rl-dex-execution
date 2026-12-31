"""verify_a19.py RUNDIR TABLE.json: Table A19 by a second route, without table_a19.py.

Point estimates with the csv module; the mean's intervals by bootstrap and the CVaR95's by influence functions (the reverse of the main script);
point estimates also against Task 011's committed analysis, and policies against its committed selection.
"""
import csv, gzip, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

D, R = Path(sys.argv[1]), json.load(open(sys.argv[2]))
T = Path(__file__).resolve().parents[1] / "task011/results"
A, S = json.load(open(T / "analysis.json"))["cells"], json.load(open(T / "selection.json"))
COLS = {"mean_tuned_mean": ("mean", "mean"), "J_tuned_mean": ("J", "mean"), "J_tuned_cvar95": ("J", "cvar95")}
Z = {"path_ci95": 1.959964, "ci_bonf9": 2.7729}


def cell(c):
    p = D / f"{c}_episodes.csv"; n, bad, x = 0, [], {}
    with (open(p) if p.exists() else gzip.open(f"{p}.gz", "rt")) as f:
        for r in csv.DictReader(f):
            if r["policy"][:7] in ("flinre_", "fquadre"): x.setdefault((r["agent_order"], r["policy"]), {})[int(r["seed"])] = float(r["shortfall_bps"])
    x = {k: np.array([v[s] for s in range(700000, 710000)]) for k, v in x.items()}
    spec = {tuple(l.split(":", 2)[:2]): l.split(":", 2)[2] for l in (T / f"policies_{c}.txt").read_text().splitlines()}
    rng = np.random.default_rng(1)

    def chk(name, a, b, tol):
        nonlocal n
        n += 1
        if abs(a - b) > tol: bad.append((c, name, a, b))
    for o, row in R["cells"][c].items():
        for obj in ("mean", "J"):
            for r, i in (("flin", 1), ("fquad", 2)): chk(f"{o} {r} {obj} coefficient", float(spec[f"{r}re_{obj}", o].split(":")[i]), S[c][o][f"{r}_{obj}"]["coef"], 1e-6 * S[c][o][f"{r}_{obj}"]["coef"])
        for col, (obj, stat) in COLS.items():
            a, q, z = x[o, f"flinre_{obj}"], x[o, f"fquadre_{obj}"], row[col]
            if stat == "mean":
                d = a - q; m = d.mean(); B = np.array([d[rng.integers(0, 10000, 10000)].mean() for _ in range(8000)])
                ci = {"path_ci95": np.quantile(B, [.025, .975]), "ci_bonf9": np.quantile(B, [.025 / 9, 1 - .025 / 9])}; s = d.std() / 100
            else:
                h = [(np.sort(v)[-500], np.sort(v)[-500:].mean(), v) for v in (a, q)]; m = h[0][1] - h[1][1]
                g = [t + np.maximum(v - t, 0) / .05 - e for t, e, v in h]; s = (g[0] - g[1]).std() / 100; ci = {k: (m - w * s, m + w * s) for k, w in Z.items()}
            chk(f"{o} {col}", m, z["d"], 1e-6); chk(f"{o} {col} Task 011", A[c][o]["gain"][f"flinre_{obj}-fquadre_{obj}"][stat]["d"], z["d"], 1e-6)
            for k, w in ci.items():
                for j in (0, 1): chk(f"{o} {col} {k}[{j}]", w[j], z[k][j], .35 * s + .01)
    return n, bad


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: z = list(ex.map(cell, R["cells"]))
    bad = sum((b for _, b in z), [])
    print(sum(n for n, _ in z), "numbers compared;", len(bad), "differ", *bad, sep="\n"); sys.exit(bool(bad))
