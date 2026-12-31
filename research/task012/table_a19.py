"""table_a19.py RUNDIR OUT.json: Table A19, linear minus quadratic urgency with free sizes under reversed fees.

RUNDIR holds the archived Task 011 episodes (.csv or .csv.gz). Nothing is simulated or tuned. Definitions: README.md.
"""
import gzip, hashlib, io, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd

R11 = Path(__file__).resolve().parents[1] / "task011/results"
CELLS, ORD = {"neg_half": "-0.5", "neg_one": "-1", "neg_double": "-2"}, {"before": "F", "random": "R", "after": "L"}
COLS = {"mean_tuned_mean": ("mean", "mean"), "J_tuned_mean": ("J", "mean"), "J_tuned_cvar95": ("J", "cvar95")}  # column: tuning objective, statistic
N, K, M, DRAWS, SEED = 10000, 500, 9, 4000, 20261239   # paths, paths in the 5% tail, cells per column, bootstrap draws and seed
Z = {"path_ci95": 1.959964, "ci_bonf9": 2.7729}        # two-sided normal quantiles at 5% and 5%/9


def raw(D, c):
    p = D / f"{c}_episodes.csv"
    return p.read_bytes() if p.exists() else gzip.decompress(Path(f"{p}.gz").read_bytes())


def cvar_boot(x, W):
    i = np.argsort(-x); c = np.minimum(np.cumsum(W[:, i].astype("i4"), 1), K)
    return np.diff(c, axis=1, prepend=0) @ x[i] / K


def reading(ci):
    return "quadratic" if ci[0] > 0 else "linear" if ci[1] < 0 else "unresolved"


def cell(job):
    D, c = job; b = raw(D, c); h = hashlib.sha256(b).hexdigest()
    assert f"{h}  {c}_episodes.csv" in (R11 / "data.sha256").read_text().splitlines(), f"{c}: not the archived file"
    e = pd.read_csv(io.BytesIO(b), usecols=["policy", "agent_order", "seed", "shortfall_bps", "forced_qty_frac", "completion_rate"])
    W = np.random.default_rng(SEED).multinomial(N, np.full(N, 1 / N), DRAWS).astype("i2"); out = {}
    for o in ORD:
        x = {}
        for p in ("flinre_mean", "fquadre_mean", "flinre_J", "fquadre_J"):
            d = e[(e.agent_order == o) & (e.policy == p)].sort_values("seed")
            assert (d.seed.values == np.arange(700000, 710000)).all() and d.completion_rate.min() == 1 and d.forced_qty_frac.max() == 0
            x[p] = d.shortfall_bps.values
        out[o] = {}
        for col, (obj, stat) in COLS.items():
            a, q = x[f"flinre_{obj}"], x[f"fquadre_{obj}"]
            if stat == "mean":
                d = a - q; s = d.std(ddof=1) / N ** .5; m = d.mean(); ci = {k: [m - z * s, m + z * s] for k, z in Z.items()}
            else:
                m = np.sort(a)[-K:].mean() - np.sort(q)[-K:].mean(); B = cvar_boot(a, W) - cvar_boot(q, W)
                ci = {"path_ci95": np.quantile(B, [.025, .975]).tolist(), "ci_bonf9": np.quantile(B, [.025 / M, 1 - .025 / M]).tolist()}
            out[o][col] = {"d": m, **ci, "point": "quadratic" if m > 0 else "linear", "reading_ci95": reading(ci["path_ci95"]), "reading_bonf9": reading(ci["ci_bonf9"])}
    return c, h, out


if __name__ == "__main__":
    D = Path(sys.argv[1])
    with ProcessPoolExecutor(3) as ex:
        z = list(ex.map(cell, [(D, c) for c in CELLS]))
    T = {c: r for c, _, r in z}; count = {}
    for col in COLS:
        count[col] = {k: {w: sum(T[c][o][col][k] == w for c in CELLS for o in ORD) for w in ("quadratic", "linear", "unresolved")} for k in ("point", "reading_ci95", "reading_bonf9")}
    Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True)
    json.dump({"input_sha256": {c: h for c, h, _ in z}, "counts": count, "cells": T}, open(sys.argv[2], "w"), indent=1, default=lambda v: v.item())
    f = lambda v: f"{v:+.1f}"
    for c, m in CELLS.items():
        for o, k in ORD.items():
            print(m, k, *(f"{f(v['d'])} [{f(v['ci_bonf9'][0])}, {f(v['ci_bonf9'][1])}]" for v in T[c][o].values()), sep=" | ")
    print(json.dumps(count))
