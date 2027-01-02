"""analyze.py RUNDIR SET OUT.json. Rules: PROTOCOL.md. Gain = other - quadratic; positive favours quadratic urgency."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd

D, S, O, DRAWS, SEED = Path(sys.argv[1]), sys.argv[2], ["before", "random", "after"], 20000, 20261401
COMP = ["slippage_ex_fee_bps", "fee_bps", "gas_bps", "drift_bps"]
NET, RUNS, T4 = "network_average", [f"dqn_s{s}" for s in (11, 13, 17, 19, 23)], 2.7764451051977987
STAT = {"mean": lambda m, c: m, "cvar95": lambda m, c: c, "J_0.25": lambda m, c: .75 * m + .25 * c}
PRIMARY = ["linre_mean-quadre_mean", "samere_mean-quadre_mean"]  # x three orderings: six comparisons
PAIRS = [(f"{a}{t}_{k}", f"{b}{t}_{k}") for k in ("mean", "J") for t in ("re", "") for a, b in (("lin", "quad"), ("same", "quad"), ("free", "fquad"), ("flin", "fquad"), ("free", "quad"))]
PAIRS += [(p, "quadre_mean") for p in ("twap", "published")] + [(NET, f"quad{t}_{k}") for t in ("re", "") for k in ("mean", "J")] + [(NET, "published")]


def tail(x, w, g):
    """Mean of the largest 5% of the weight. w: draws x weeks; g: week of each episode"""
    i = np.argsort(-x); s = x[i]; m = np.zeros((len(x) + 1, w.shape[1])); m[np.arange(1, len(x) + 1), g[i]] = 1
    v = m.copy(); v[1:] *= s[:, None]; m, v = np.cumsum(m, 0), np.cumsum(v, 0)  # count and sum of the k largest, by week
    need = .05 * (w @ m[-1]); lo, hi = np.zeros(len(w), int), np.full(len(w), len(x))
    while (hi - lo > 1).any():  # last k whose weight is at most `need`
        k = (lo + hi) // 2; ok = (w * m[k]).sum(1) <= need; lo, hi = np.where(ok, k, lo), np.where(ok, hi, k)
    return ((w * v[lo]).sum(1) + (need - (w * m[lo]).sum(1)) * s[lo]) / need


def one(o):
    use = ["policy", "agent_order", "seed", "shortfall_bps", "terminal_penalty_bps", "completion_rate", "forced_qty_frac", "actions", *COMP]
    e = pd.read_csv(D / f"{S}_episodes.csv", usecols=use); e = e[e.agent_order == o]
    ix = pd.read_csv(D / f"{S}_index.csv"); wk = ix.week.to_numpy(); u, wi = np.unique(wk, return_inverse=True)
    a = pd.read_csv(D / f"{S}_actions.csv", usecols=["policy", "agent_order", "seed", "shortfall_bps"]).merge(e, on=["policy", "agent_order", "seed"], suffixes=("_b", ""))
    chk = {"reconciliation": float((e.shortfall_bps - e[COMP].sum(axis=1) - e.terminal_penalty_bps).abs().max()), "min_completion": float(e.completion_rate.min()), "network_replay_gap": float((a.shortfall_bps_b - a.shortfall_bps).abs().max()), "replayed": len(a), "weeks": len(u), "episodes": len(ix)}
    g = {p: d.sort_values("seed") for p, d in e.groupby("policy")}
    assert len(g) == 32 and all(np.array_equal(d.seed.to_numpy(), ix.seed.to_numpy()) for d in g.values()) and len(a) == 6 * len(ix)
    names = sorted(({q for p in PAIRS for q in p} - {NET}) | set(RUNS)); x = {p: g[p].shortfall_bps.to_numpy() for p in names}; dr = {p: g[p].drift_bps.to_numpy() for p in names}
    rng = np.random.default_rng(SEED); bm, bv, bd = ({p: [] for p in names} for _ in range(3)); one_ = np.ones((1, len(u))); by = lambda v: np.bincount(wi, v, len(u))
    w = np.concatenate([rng.multinomial(len(u), np.full(len(u), 1 / len(u)), 500) for _ in range(DRAWS // 500)]).astype(float); n = w @ by(np.ones(len(ix)))
    for p in names:
        bm[p].append(w @ by(x[p]) / n); bv[p].append(tail(x[p], w, wi)); bd[p].append(w @ by(dr[p]) / n)
    B = {p: (np.concatenate(bm[p]), np.concatenate(bv[p])) for p in names}; bd = {p: np.concatenate(v) for p, v in bd.items()}
    P = {p: (x[p].mean(), tail(x[p], one_, wi)[0]) for p in names}
    R = {"policies": {p: {c: float(d[c].mean()) for c in ["shortfall_bps", *COMP, "forced_qty_frac"]} | {"cvar95": float(tail(d.shortfall_bps.to_numpy(), one_, wi)[0]), "steps_traded": float(50 - d.actions.str.count("0").mean())} for p, d in g.items()}, "gain": {}}
    for p, q in PAIRS:
        A = RUNS if p == NET else [p]; z = R["gain"][f"{p}-{q}"] = {}
        for k, f in STAT.items():
            b = np.mean([f(*B[r]) for r in A], 0) - f(*B[q]); runs = [float(f(*P[r]) - f(*P[q])) for r in A]
            z[k] = {"d": float(np.mean(runs)), "ci95": np.quantile(b, [.025, .975]).tolist()}
            if p == NET:
                s = np.std(runs, ddof=1) * T4 / 5 ** .5; z[k] |= {"runs": runs, "run_ci95": [z[k]["d"] - s, z[k]["d"] + s]}
            if k == "mean" and f"{p}-{q}" in PRIMARY:
                z[k]["ci_bonf6"] = np.quantile(b, [.025 / 6, 1 - .025 / 6]).tolist()
            lo, hi = z[k].get("ci_bonf6", z[k]["ci95"])
            if p == NET: lo, hi = min(lo, z[k]["run_ci95"][0]), max(hi, z[k]["run_ci95"][1])
            z[k]["reading"] = "quadratic" if lo > 0 else "other" if hi < 0 else "unresolved"
        b = np.mean([B[r][0] - bd[r] for r in A], 0) - (B[q][0] - bd[q])
        z["mean_without_drift"] = {"d": float(np.mean([P[r][0] - dr[r].mean() for r in A]) - P[q][0] + dr[q].mean()), "ci95": np.quantile(b, [.025, .975]).tolist()}
    return o, R, chk


if __name__ == "__main__":
    out = {"set": S, "cells": {}, "checks": {}}
    with ProcessPoolExecutor(3) as ex:
        for o, r, c in ex.map(one, O):
            out["cells"][o], out["checks"][o] = r, c
    L = [out["cells"][o]["gain"][p]["mean"]["reading"] for p in PRIMARY for o in O]
    out["primary"] = {k: L.count(k) for k in ("quadratic", "other", "unresolved")} | {"claim_holds": L.count("quadratic") == 6}
    json.dump(out, open(sys.argv[3], "w"), indent=1)
