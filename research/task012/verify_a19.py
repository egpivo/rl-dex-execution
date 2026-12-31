"""verify_a19.py RUNDIR TABLE.json: Table A19 by a second route, without table_a19.py.

Point estimates with the csv module; the mean's intervals by bootstrap and the CVaR95's by influence functions (the reverse of the main script);
the mean's intervals also from the paired standard error, the average width of the CVaR95's, and every reading and count;
point estimates also against Task 011's committed analysis, and policies against its committed selection.
"""
import csv, gzip, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import NormalDist
import numpy as np

D, R = Path(sys.argv[1]), json.load(open(sys.argv[2]))
T = Path(__file__).resolve().parents[1] / "task011/results"
A, S = json.load(open(T / "analysis.json"))["cells"], json.load(open(T / "selection.json"))
COLS = {"mean_tuned_mean": ("mean", "mean"), "J_tuned_mean": ("J", "mean"), "J_tuned_cvar95": ("J", "cvar95")}
Z = {"path_ci95": NormalDist().inv_cdf(1 - .025), "ci_bonf9": NormalDist().inv_cdf(1 - .025 / 9)}


def cell(c):
    p = D / f"{c}_episodes.csv"; n, bad, x, wid = 0, [], {}, []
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
            for k, q9 in Z.items():
                lo, hi = z[k]
                if stat == "mean":
                    for e, w in ((lo, m - q9 * s), (hi, m + q9 * s)): chk(f"{o} {col} {k} direct", e, w, 2e-4)
                else: wid.append((k, (hi - lo) / 2 / s))
            for name, lo, hi in (("point", z["d"], z["d"]), ("reading_ci95", *z["path_ci95"]), ("reading_bonf9", *z["ci_bonf9"])):
                chk(f"{o} {col} {name} {z[name]}", z[name] == ("quadratic" if lo > 0 else "linear" if hi < 0 else "unresolved"), 1, 0)
            for k, w in ci.items():
                for j in (0, 1): chk(f"{o} {col} {k}[{j}]", w[j], z[k][j], .35 * s + .01)
    return n, bad, wid


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: z = list(ex.map(cell, R["cells"]))
    bad, n = sum((b for _, b, _ in z), []), sum(n for n, _, _ in z)
    for k, q in Z.items():   # nine cells averaged: tells a correction for 9 from one for 27
        w = np.mean([v for _, _, u in z for j, v in u if j == k]); n += 1
        if abs(w / q - 1) > .05: bad.append(("CVaR95 width", k, w, q))
    for col, c in R["counts"].items():
        for name, v in c.items():
            for r, m in v.items():
                n += 1; t = sum(y[col][name] == r for x in R["cells"].values() for y in x.values())
                if t != m: bad.append(("count", col, name, r, t, m))
    print(n, "numbers compared;", len(bad), "differ", *bad, sep="\n"); sys.exit(bool(bad))
