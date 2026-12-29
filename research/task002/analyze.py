"""Task 002 analysis. Usage: analyze.py EPISODES.csv STEPS.f32 OUT.json. Rules: PLAN.md."""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "config.json").read_text())
SEEDS = CFG["training"]["framework_seeds"]
RUNS = [f"dqn_s{s}" for s in SEEDS]
ORDERS = ["before", "random", "after"]
COMP = ["slippage_ex_fee_bps", "fee_bps", "gas_bps", "drift_bps"]
FORCED = ["forced_slippage_bps", "forced_fee_bps", "forced_gas_bps", "forced_drift_bps"]
T4 = 2.7764451051977987
H = 50


def cvar(x, a=.05):
    k = int(round(a * len(x)))
    return float(np.sort(x)[-k:].mean())


def boot(cells, draws, seed):
    """Paired path bootstrap: {cell: (means, cvars)} from one shared set of draws."""
    n = len(next(iter(cells.values())))
    k, rng = int(round(.05 * n)), np.random.default_rng(seed)
    o = {c: np.argsort(-x) for c, x in cells.items()}
    sx = {c: x[o[c]] for c, x in cells.items()}
    m = {c: np.empty(draws) for c in cells}
    v = {c: np.empty(draws) for c in cells}
    for b in range(draws):
        w = np.bincount(rng.integers(0, n, n), minlength=n)
        for c, x in cells.items():
            m[c][b] = w @ x / n
            ww = w[o[c]]
            top = np.diff(np.minimum(np.cumsum(ww), k), prepend=0)
            v[c][b] = top @ sx[c] / k
    return m, v


ci = lambda z: [float(q) for q in np.quantile(z, [.025, .975])]


def between(x):
    x = np.asarray(x, float)
    s, m = x.std(ddof=1), x.mean()
    return {"runs": x.tolist(), "mean": m, "sd": s, "min": x.min(), "max": x.max(), "t95": [m - T4 * s / 5 ** .5, m + T4 * s / 5 ** .5]}


def crossover(dm, dc, bdm, bdc):
    """lambda where J ties; dm, dc = policy minus benchmark."""
    has = bdm * bdc < 0
    lam = bdm[has] / (bdm[has] - bdc[has])
    return {"d_mean": dm, "d_cvar": dc, "lambda": dm / (dm - dc) if dm * dc < 0 else None,
            "share_of_draws_with_crossover": float(has.mean()), "ci95_given_crossover": ci(lam) if has.sum() > 20 else None,
            "stable": bool(has.mean() >= .95)}


def ols(y, X):
    X = np.column_stack([np.ones(len(y)), X])
    xtx = np.linalg.inv(X.T @ X)
    b = xtx @ X.T @ y
    e = y - X @ b
    V = xtx @ (X.T * e ** 2) @ X @ xtx * len(y) / (len(y) - X.shape[1])
    return b, np.sqrt(np.diag(V))


def main():
    ep = pd.read_csv(sys.argv[1], dtype={"actions": str})
    st = np.memmap(sys.argv[2], "<f4", "r").reshape(len(ep), H, 12)
    draws = CFG["bootstrap"]["draws"]
    out = {"n_paths": int(ep.seed.nunique()), "seeds": [int(ep.seed.min()), int(ep.seed.max())]}
    ep["resid"] = ep.shortfall_bps - ep[COMP].sum(axis=1) - ep.terminal_penalty_bps
    ep["fresid"] = ep.forced_total_bps - ep[FORCED].sum(axis=1)
    out["reconciliation"] = {"rows": len(ep), "max_abs_total_minus_components": ep.resid.abs().max(),
                             "max_abs_forced_minus_components": ep.fresid.abs().max(),
                             "max_terminal_penalty": ep.terminal_penalty_bps.abs().max(), "min_completion": ep.completion_rate.min()}
    lam = np.arange(0, 1 + 1e-9, CFG["lambda_grid_step"])
    out["lambda_grid"] = lam.round(4).tolist()
    for order in ORDERS:
        g = {p: d.sort_values("seed") for p, d in ep[ep.agent_order == order].groupby("policy")}
        ref = next(iter(g.values())).seed.to_numpy()
        assert all((d.seed.to_numpy() == ref).all() for d in g.values()) and len(set(ref)) == len(ref)
        la = f"lookahead_k{CFG['lookahead_kappa_primary'][order]}"
        x = {p: d.shortfall_bps.to_numpy() for p, d in g.items()}
        runs = [r for r in RUNS if r in g]
        dqn = ["dqn_original"] + runs
        bm, bv = boot(x, draws, CFG["bootstrap"]["seed"])
        M, V = {p: x[p].mean() for p in x}, {p: cvar(x[p]) for p in x}
        R = out[order] = {"lookahead_primary": la, "policies": {}, "edge": {}, "between_training": {}}
        for p, d in g.items():
            v, fq = x[p], d.forced_qty_frac.to_numpy()
            R["policies"][p] = {"mean": M[p], "mean_ci95": ci(bm[p]), "sd": v.std(ddof=1), **{f"p{q}": np.quantile(v, q / 100) for q in (50, 90, 95, 99)},
                                "cvar95": V[p], "cvar95_ci95": ci(bv[p]), "wait_share": d.wait_share.mean(),
                                "components": {c: d[c].mean() for c in COMP},
                                "forced_components": {c: d[c].mean() for c in FORCED}, "forced_total": d.forced_total_bps.mean(),
                                "forced_qty_mean": fq.mean(), **{f"forced_over_{t}": (fq > t).mean() for t in CFG["forced_qty_thresholds"]},
                                "forced_any": (fq > 0).mean(),
                                "worst5pct_components": {c: d[c].to_numpy()[np.argsort(-v)[:int(round(.05 * len(v)))]].mean() for c in COMP + ["forced_total_bps", "forced_qty_frac"]}}
        for p in dqn:
            R["edge"][p] = {}
            for b in dict.fromkeys([la, "lookahead_k16", "twap"]):
                R["edge"][p][b] = {"d_mean": M[p] - M[b], "d_mean_ci95": ci(bm[p] - bm[b]), "d_cvar95": V[p] - V[b], "d_cvar95_ci95": ci(bv[p] - bv[b]),
                                   "loss_frequency": float((x[p] > x[b]).mean()), "d_components": {c: float((g[p][c].to_numpy() - g[b][c].to_numpy()).mean()) for c in COMP}}
        if len(runs) == 5:
            for b in dict.fromkeys([la, "lookahead_k16", "twap"]):
                R["between_training"][b] = {
                    "d_mean": {**between([M[r] - M[b] for r in runs]), "path_ci95_of_average": ci(np.mean([bm[r] for r in runs], 0) - bm[b])},
                    "d_cvar95": {**between([V[r] - V[b] for r in runs]), "path_ci95_of_average": ci(np.mean([bv[r] for r in runs], 0) - bv[b])},
                    "d_components": {c: between([R["edge"][r][b]["d_components"][c] for r in runs]) for c in COMP}}
            for k in ("mean", "sd", "p95", "p99", "cvar95", "forced_total", "forced_qty_mean", "forced_over_0.05", "forced_over_0.1", "wait_share"):
                R["between_training"][k] = between([R["policies"][r][k] for r in runs])
        # mean-tail preference
        pref = R["preference"] = {"pairs": {}, "regions": {}}
        cand = {p: (M[p], V[p], bm[p], bv[p]) for p in dqn + [la, "twap"]}
        if len(runs) == 5:
            cand["dqn_replicate_average"] = tuple(np.mean([z[r] for r in runs], 0) for z in (M, V, bm, bv))
        for p in [c for c in cand if c.startswith("dqn")]:
            pref["pairs"][p] = {b: crossover(cand[p][0] - cand[b][0], cand[p][1] - cand[b][1], cand[p][2] - cand[b][2], cand[p][3] - cand[b][3]) for b in (la, "twap")}
            trio = [p, la, "twap"]
            J = np.array([(1 - lam) * cand[q][0] + lam * cand[q][1] for q in trio])
            BJ = np.array([(1 - lam)[None] * cand[q][2][:, None] + lam[None] * cand[q][3][:, None] for q in trio]).argmin(0)
            pref["regions"][p] = {"J": dict(zip(["dqn", "lookahead", "twap"], J.tolist())), "best": [["dqn", "lookahead", "twap"][i] for i in J.argmin(0)],
                                  "share_best": {q: (BJ == i).mean(0).tolist() for i, q in enumerate(["dqn", "lookahead", "twap"])}}
        pref["pairs"][la] = {"twap": crossover(M[la] - M["twap"], V[la] - V["twap"], bm[la] - bm["twap"], bv[la] - bv["twap"])}
        # inventory
        inv = R["inventory"] = {}
        for p, d in g.items():
            a = np.asarray(st[d.index.to_numpy()], dtype=float)
            S, rem, qty, cash, gas = a[:, :, 0], a[:, :, 1] / 50, a[:, :, 2] + a[:, :, 3], a[:, :, 4], a[:, :, 6]
            uni = 1 - np.arange(H) / H
            inv[p] = {"mean_remaining": rem.mean(0).tolist(), "p10_remaining": np.quantile(rem, .1, 0).tolist(), "p90_remaining": np.quantile(rem, .9, 0).tolist(),
                      "signed_gap_to_uniform": (rem - uni).mean(), "abs_gap_to_uniform": np.abs(rem - uni).mean(), "mean_squared_remaining": (rem ** 2).mean(),
                      "remaining_after_action_last_step": float((a[:, -1, 11] / 50).mean()), "exposure": {}}
            for k in CFG["exposure_steps"]:
                later = ((cash[:, k:] + gas[:, k:]).sum(1) - qty[:, k:].sum(1) * S[:, k]) / (50 * S[:, 0]) * 1e4
                move = (S[:, k] / S[:, 0] - 1) * 1e4
                quote = np.minimum(a[:, k, 9] + a[:, k, 7] * 1e4, a[:, k, 10] + a[:, k, 8] * 1e4)
                # TWAP's remaining share is a fixed schedule, so it has no slope
                varies = rem[:, k].std() > 1e-6
                b, se = ols(later, np.column_stack([rem[:, k], move, quote])) if varies else ([None] * 2, None)
                edges = np.quantile(rem[:, k], np.linspace(0, 1, 6))
                q = np.clip(np.searchsorted(edges, rem[:, k], "right") - 1, 0, 4)
                inv[p]["exposure"][str(k)] = {
                    "mean_remaining": rem[:, k].mean(), "later_cost": later.mean(), "slope_bps_per_10pct_remaining": b[1] / 10 if varies else None,
                    "slope_ci95": [(b[1] - 1.96 * se[1]) / 10, (b[1] + 1.96 * se[1]) / 10] if varies else None,
                    "quintiles": [{"remaining": rem[q == i, k].mean(), "later_cost_bps_of_order": later[q == i].mean(), "later_cost_sd": later[q == i].std(),
                                   "later_cost_per_remaining_unit": later[q == i].sum() / max(rem[q == i, k].sum(), 1e-12), "total_shortfall": d.shortfall_bps.to_numpy()[q == i].mean(), "n": int((q == i).sum())} for i in range(5) if varies and (q == i).any()]}
    Path(sys.argv[3]).write_text(json.dumps(out, indent=1, default=lambda z: z.item() if hasattr(z, "item") else z) + "\n")


if __name__ == "__main__":
    main()
