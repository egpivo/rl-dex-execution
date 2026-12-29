"""analyze.py RUNDIR E1_DAILY.csv OUT.json. Needs RUNDIR/{S0,S1,S1lo,S1hi,S2}_{episodes.csv,steps.f32} and scenario files. Rules: PROTOCOL.md."""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd

_s = importlib.util.spec_from_file_location("t2", Path(__file__).resolve().parents[1] / "task002/analyze.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)
cvar, ci, between, RUNS, COMP = t2.cvar, t2.ci, t2.between, t2.RUNS, t2.COMP
DIR, SC, A = Path(sys.argv[1]), ["S0", "S1", "S2", "S1lo", "S1hi"], "dqn_average"
RULES = ["published", "t3_retuned", "t3_aware", "twap"]
STAT = {"mean": lambda m, c: m, "cvar95": lambda m, c: c, "J_0.25": lambda m, c: .75 * m + .25 * c}


def wstats(x, w):
    """Weighted mean and CVaR95 (worst 5% of weight)."""
    o = np.argsort(-x)
    c, k = np.cumsum(w[o]), .05 * w.sum()
    return w @ x / w.sum(), np.diff(np.minimum(c, k), prepend=0) @ x[o] / k


def one(order):
    X, R, extra = {}, {"policies": {}}, {}
    for s in SC:
        ep = pd.read_csv(DIR / f"{s}_episodes.csv", dtype={"actions": str})
        st = np.memmap(DIR / f"{s}_steps.f32", "<f4", "r").reshape(len(ep), 50, 12)
        R["policies"][s] = {}
        for p, d in ep[ep.agent_order == order].groupby("policy"):
            d = d.sort_values("seed")
            assert (d.seed.to_numpy() == np.arange(600000, 610000)).all()
            x = X[s, p] = d.shortfall_bps.to_numpy()
            a = st[d.index.to_numpy()]
            left = ((a[:, :, 1] - a[:, :, 2] - a[:, :, 3]) / 50).clip(0)
            R["policies"][s][p] = {"mean": x.mean(), "sd": x.std(ddof=1), "cvar95": cvar(x), "J_0.25": .75 * x.mean() + .25 * cvar(x), "exposure_m": float((left ** 2).mean()), "forced_qty": d.forced_qty_frac.mean(),
                                   "forced_cost": d.forced_total_bps.mean(), "components": {c: d[c].mean() for c in COMP}, "wait_share": float(((a[:, :, 2] + a[:, :, 3]) == 0).mean())}
    bm, bv = {}, {}
    n, k, rng = 10000, 500, np.random.default_rng(20261231)
    idx = [np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(4000)]
    for key, x in X.items():  # the same episode draws in every scenario
        o = np.argsort(-x); sx = x[o]
        bm[key] = np.array([w @ x / n for w in idx])
        bv[key] = np.array([np.diff(np.minimum(np.cumsum(w[o]), k), prepend=0) @ sx / k for w in idx])
    M, V = {q: x.mean() for q, x in X.items()}, {q: cvar(x) for q, x in X.items()}
    for s in SC:
        for D in (M, V, bm, bv):
            D[s, A] = np.mean([D[s, r] for r in RUNS], 0)
    est = lambda f, s, p, q=None: f(M[s, p] - (M[s, q] if q else 0), V[s, p] - (V[s, q] if q else 0))
    bs = lambda f, s, p, q=None: f(bm[s, p] - (bm[s, q] if q else 0), bv[s, p] - (bv[s, q] if q else 0))
    pol = ["dqn_original", *RUNS, A, *RULES]
    R["change"] = {f"{b}-{a}": {p: {k: {"d": est(f, b, p) - est(f, a, p), "path_ci95": ci(bs(f, b, p) - bs(f, a, p))} for k, f in STAT.items()} for p in pol} for a, b in (("S0", "S1"), ("S1", "S2"))}
    R["vs_rule"], R["vs_rule_change"], R["reading"] = {}, {}, {}
    for q in RULES:
        R["vs_rule"][q] = {s: {k: {"d": est(f, s, A, q), "path_ci95": ci(bs(f, s, A, q)), **{z: v for z, v in between([est(f, s, r, q) for r in RUNS]).items() if z in ("runs", "t95")}, "original": est(f, s, "dqn_original", q)} for k, f in STAT.items()} for s in SC}
        R["vs_rule_change"][q] = {f"{b}-{a}": {k: {"d": est(f, b, A, q) - est(f, a, A, q), "path_ci95": ci(bs(f, b, A, q) - bs(f, a, A, q)), "t95": between([est(f, b, r, q) - est(f, a, r, q) for r in RUNS])["t95"]} for k, f in STAT.items()} for a, b in (("S0", "S1"), ("S1", "S2"))}
        R["reading"][q] = {s: {k: ("rule" if min(v["path_ci95"][0], v["t95"][0]) > 0 else "DQN" if max(v["path_ci95"][1], v["t95"][1]) < 0 else "unresolved") for k, v in R["vs_rule"][q][s].items()} for s in SC}
    R["ranking"] = {s: {k: sorted([A, *RULES], key=lambda p: est(f, s, p)) for k, f in STAT.items()} for s in SC}
    R["cvar_spread_over_runs"] = {s: float(np.ptp([V[s, r] for r in RUNS])) for s in SC}
    # S2: pooled against within-decile CVaR, and results by volatility
    vol = pd.read_csv(DIR / "S2.csv")
    dec = pd.qcut(vol.sigma.rank(method="first"), 10, labels=False).to_numpy()
    R["s2_conditional"] = {p: {"pooled_cvar95": V["S2", p], "average_decile_cvar95": float(np.mean([np.mean([cvar(X["S2", r][dec == j]) for r in (RUNS if p == A else [p])]) for j in range(10)])),
                               "by_decile": [{"sigma": float(vol.sigma[dec == j].mean()), **{k: float(np.mean([g(X["S2", r][dec == j]) for r in (RUNS if p == A else [p])])) for k, g in (("mean", np.mean), ("cvar95", cvar))}} for j in range(10)],
                               "share_of_worst5pct_in_top_decile": float(np.mean([(dec[np.argsort(-X["S2", r])[:500]] == 9).mean() for r in (RUNS if p == A else [p])]))} for p in ["dqn_original", A, *RULES]}
    # empirical volatility uncertainty in S2: reweight episodes by block-resampled days
    day = {v: i for i, v in enumerate(pd.read_csv(sys.argv[2]).day)}
    e = vol.day.map(day).to_numpy()
    rng, B = np.random.default_rng(20261232), []
    for _ in range(1000):
        w = np.bincount((rng.integers(0, 942, 136)[:, None] + np.arange(7)).ravel()[:948], minlength=948)[e].astype(float)
        z = {p: wstats(X["S2", p], w) for p in [*RUNS, *RULES]}
        z[A] = tuple(np.mean([z[r] for r in RUNS], 0))
        B.append({p: z[p] for p in [A, *RULES]})
    R["s2_volatility_uncertainty"] = {"level": {p: {k: ci([f(*b[p]) for b in B]) for k, f in STAT.items()} for p in [A, *RULES]}, "vs_rule": {q: {k: ci([f(b[A][0] - b[q][0], b[A][1] - b[q][1]) for b in B]) for k, f in STAT.items()} for q in RULES}}
    return order, R


def rolling(s):
    ep = pd.read_csv(DIR / f"{s}_episodes.csv", usecols=["policy", "agent_order", "seed"])
    i = ep[(ep.policy == "twap") & (ep.agent_order == "after")].index.to_numpy()
    P = np.memmap(DIR / f"{s}_steps.f32", "<f4", "r").reshape(len(ep), 50, 12)[i, :, 0].astype(float)
    r = np.diff(np.log(P), axis=1)
    return np.concatenate([r[:, max(0, t - 20):t].std(1, ddof=1) * 525600 ** .5 for t in range(2, 50)])


if __name__ == "__main__":
    out = {"scenarios": json.load(open(DIR / "scenarios.json")), "checks": {}}
    for s in SC:
        ep = pd.read_csv(DIR / f"{s}_episodes.csv")
        out["checks"][s] = {"rows": len(ep), "max_reconciliation_error": float((ep.shortfall_bps - ep[COMP].sum(axis=1) - ep.terminal_penalty_bps).abs().max()), "min_completion": float(ep.completion_rate.min())}
    ref = np.quantile(rolling("S0"), .999)
    out["volatility_input"] = {"s0_q999": float(ref), "share_above": {s: float((rolling(s) > ref).mean()) for s in SC}}
    with ProcessPoolExecutor(3) as ex:
        out.update(ex.map(one, ["before", "random", "after"]))
    json.dump(out, open(sys.argv[3], "w"), indent=1, default=lambda z: z.item() if hasattr(z, "item") else z.tolist())
