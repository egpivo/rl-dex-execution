"""Task 003 analysis. Usage: analyze.py EPISODES.csv STEPS.f32 SELECTION.json OUT.json. Rules: PROTOCOL.md."""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "config.json").read_text())
_s = importlib.util.spec_from_file_location("t2", HERE.parent / "task002/analyze.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)
cvar, boot, ci, between, crossover, RUNS, COMP, H = t2.cvar, t2.boot, t2.ci, t2.between, t2.crossover, t2.RUNS, t2.COMP, 50
LAMS = [CFG["lambda_primary"], *CFG["lambda_secondary"]]
GRID = np.arange(0, 1.0001, .01)
J = lambda m, c, l: (1 - l) * m + l * c
V1 = 1e8 * np.expm1(.25 / 525600)  # exact one-step variance factor; approximation uses sigma^2 Delta


def mixture(x, draws, seed):
    """CVaR95 of drawing a network at random for each path, with a path bootstrap."""
    X = np.stack([x[r] for r in RUNS])
    n, z = X.shape[1], X.ravel()
    o = np.argsort(-z)
    path, sz, k, rng = np.tile(np.arange(n), 5)[o], z[o], int(round(.05 * n)) * 5, np.random.default_rng(seed)
    b = np.empty(draws)
    for i in range(draws):
        w = np.bincount(rng.integers(0, n, n), minlength=n)[path]
        b[i] = np.diff(np.minimum(np.cumsum(w), k), prepend=0) @ sz / k
    return cvar(z), b


def one(order):
    ep = pd.read_csv(sys.argv[1], dtype={"actions": str})
    st = np.memmap(sys.argv[2], "<f4", "r").reshape(len(ep), H, 12)
    sel = json.loads(Path(sys.argv[3]).read_text())["selected"][order]
    g = {p: d.sort_values("seed") for p, d in ep[ep.agent_order == order].groupby("policy")}
    ref = next(iter(g.values())).seed.to_numpy()
    assert all((d.seed.to_numpy() == ref).all() for d in g.values()) and len(set(ref)) == len(ref)
    x = {p: d.shortfall_bps.to_numpy() for p, d in g.items()}
    draws, seed = CFG["bootstrap"]["draws"], CFG["bootstrap"]["seed"]
    bm, bv = boot(x, draws, seed)
    M, V = {p: x[p].mean() for p in x}, {p: cvar(x[p]) for p in x}
    A = "dqn_replicate_average"
    M[A], V[A], bm[A], bv[A] = (np.mean([z[r] for r in RUNS], 0) for z in (M, V, bm, bv))
    tuned = {"original_tuned": sel["original"]["0.25"]["policy"], "risk_aware_tuned": sel["risk_aware"]["0.25"]["policy"]}
    R = {"tuned": tuned, "policies": {}, "vs": {}, "retuned": {}, "curve": {}, "theory": {}}
    for p, d in g.items():
        a = np.asarray(st[d.index.to_numpy()], float)
        S, post, D = a[:, :, 0], (a[:, :, 1] - a[:, :, 2] - a[:, :, 3]) / 50, d.drift_bps.to_numpy()
        post[:, -1] = 0  # forced completion
        inc = np.diff(S, axis=1)
        ident = 1e4 / S[:, 0] * (post[:, :-1] * inc).sum(1)
        cond = V1 * ((post[:, :-1] * S[:, :-1]) ** 2).sum(1) / S[:, 0] ** 2
        m = (post ** 2).mean(1)
        approx = 1e8 * .25 / 525600 * H * m
        rng = np.random.default_rng(seed)
        ix = rng.integers(0, len(D), (2000, len(D)))
        rest = x[p] - D
        R["theory"][p] = {"max_identity_error_bps": np.abs(ident - D).max(), "mean_drift": D.mean(), "se_mean_drift": D.std(ddof=1) / len(D) ** .5,
                          "sd_drift": D.std(ddof=1), "sd_exact": cond.mean() ** .5, "sd_approx": approx.mean() ** .5,
                          "variance_ratio": D.var(ddof=1) / cond.mean(), "variance_ratio_ci95": ci(D[ix].var(axis=1, ddof=1) / cond[ix].mean(1)),
                          "variance_split": {"drift": D.var(ddof=1), "other": rest.var(ddof=1), "twice_cov": 2 * np.cov(D, rest)[0, 1], "total": x[p].var(ddof=1)},
                          "m_mean": m.mean(), "m_sd_across_paths": m.std(ddof=1)}
        fq = d.forced_qty_frac.to_numpy()
        w = np.argsort(-x[p])[:int(round(.05 * len(D)))]
        R["policies"][p] = {"mean": M[p], "mean_ci95": ci(bm[p]), "sd": x[p].std(ddof=1), **{f"p{q}": np.quantile(x[p], q / 100) for q in (50, 90, 95, 99)},
                            "cvar95": V[p], "cvar95_ci95": ci(bv[p]), **{f"J_{l}": J(M[p], V[p], l) for l in LAMS}, "exposure_m": m.mean(),
                            "components": {c: d[c].mean() for c in COMP}, "forced_total": d.forced_total_bps.mean(), "forced_qty_mean": fq.mean(),
                            "forced_over_5pct": (fq > .05).mean(), "mean_remaining": (a[:, :, 1] / 50).mean(0).tolist(),
                            "worst5pct": {c: d[c].to_numpy()[w].mean() for c in COMP + ["forced_total_bps", "forced_qty_frac"]}}
    R["policies"][A] = {"mean": M[A], "cvar95": V[A], **{f"J_{l}": J(M[A], V[A], l) for l in LAMS}}
    R["between_training"] = {k: between([R["policies"][r][k] for r in RUNS]) for k in ["mean", "sd", "p95", "p99", "cvar95", "exposure_m", "forced_total", "forced_qty_mean", "forced_over_5pct"] + [f"J_{l}" for l in LAMS]}
    mc, mb = mixture(x, draws, seed)
    R["mixture"] = {"cvar95": mc, "cvar95_ci95": ci(mb), "average_network_cvar95": V[A]}
    bench = {**tuned, "original_published": "lookahead_k16", "twap": "twap"}

    def diff(p, q):
        o = {"d_mean": M[p] - M[q], "d_mean_ci95": ci(bm[p] - bm[q]), "d_cvar95": V[p] - V[q], "d_cvar95_ci95": ci(bv[p] - bv[q]),
             "J": {str(l): {"d": J(M[p], V[p], l) - J(M[q], V[q], l), "path_ci95": ci(J(bm[p] - bm[q], bv[p] - bv[q], l))} for l in LAMS},
             "crossover": crossover(M[p] - M[q], V[p] - V[q], bm[p] - bm[q], bv[p] - bv[q])}
        if p == A:
            for l in LAMS:
                o["J"][str(l)]["between_training"] = between([J(M[r] - M[q], V[r] - V[q], l) for r in RUNS])
            o["d_mean_between"], o["d_cvar95_between"] = between([M[r] - M[q] for r in RUNS]), between([V[r] - V[q] for r in RUNS])
            o["d_components_between"] = {c: between([(g[r][c].to_numpy() - g[q][c].to_numpy()).mean() for r in RUNS]) for c in COMP}
        else:
            o["loss_frequency"] = float((x[p] > x[q]).mean())
            o["d_components"] = {c: float((g[p][c].to_numpy() - g[q][c].to_numpy()).mean()) for c in COMP}
        return o

    for bn, b in bench.items():
        R["vs"][bn] = {p: diff(p, b) for p in [A, "dqn_original", *RUNS]}
        for on, q in bench.items():
            if on != bn and q != b:
                R["vs"][bn][on] = diff(q, b)
    d = R["vs"]["risk_aware_tuned"][A]["J"][str(CFG["lambda_primary"])]
    lo, hi = d["path_ci95"], d["between_training"]["t95"]
    R["reading"] = "rule better" if min(lo[0], hi[0]) > 0 else "DQN better" if max(lo[1], hi[1]) < 0 else "unresolved"
    R["retuned"] = {l: {f: {"policy": q, "J": J(M[q], V[q], float(l)), "dqn_average_minus_rule": J(M[A] - M[q], V[A] - V[q], float(l)),
                            "path_ci95": ci(J(bm[A] - bm[q], bv[A] - bv[q], float(l))), "t95": between([J(M[r] - M[q], V[r] - V[q], float(l)) for r in RUNS])["t95"]}
                        for f, q in ((f, sel[f][l]["policy"]) for f in ("original", "risk_aware"))} for l in map(str, LAMS)}
    R["curve"] = {n: {"J": J(M[p], V[p], GRID).tolist(), "lo": np.quantile(J(bm[p][:, None], bv[p][:, None], GRID), .025, 0).tolist(), "hi": np.quantile(J(bm[p][:, None], bv[p][:, None], GRID), .975, 0).tolist()}
                  for n, p in {**bench, A: A, "dqn_original": "dqn_original", **{r: r for r in RUNS}}.items()}
    return order, R


if __name__ == "__main__":
    ep = pd.read_csv(sys.argv[1], dtype={"actions": str})
    out = {"seeds": [int(ep.seed.min()), int(ep.seed.max())], "rows": len(ep), "n_paths": int(ep.seed.nunique()), "lambda_grid": GRID.round(2).tolist(),
           "max_reconciliation_error": float((ep.shortfall_bps - ep[COMP].sum(axis=1) - ep.terminal_penalty_bps).abs().max()), "min_completion": float(ep.completion_rate.min())}
    with ProcessPoolExecutor(3) as ex:
        out.update(ex.map(one, ["before", "random", "after"]))
    Path(sys.argv[4]).write_text(json.dumps(out, indent=1, default=lambda z: z.item() if hasattr(z, "item") else z.tolist()) + "\n")
