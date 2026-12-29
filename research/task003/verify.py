"""Independent checks of Task 003. Shares no code with analyze.py.
Usage: verify.py DQN_ACTIONS.csv EPISODES.csv STEPS.f32 SELECTION.json TUNING.csv ANALYSIS.json OUT.json"""
import json, sys
import numpy as np
import pandas as pd

dqn, ep = (pd.read_csv(p, dtype={"actions": str}) for p in sys.argv[1:3])
st = np.fromfile(sys.argv[3], "<f4").reshape(len(ep), 50, 12)
sel, tun, an = json.load(open(sys.argv[4])), pd.read_csv(sys.argv[5]), json.load(open(sys.argv[6]))
out, N, KEY = {}, 50_000.0, ["policy", "agent_order", "seed"]
m = dqn.merge(ep, on=KEY, suffixes=("_b", "_r"))
out["bridge_vs_replay"] = {"episodes": len(m), "max_abs_bps": float((m.shortfall_bps_b - m.shortfall_bps_r).abs().max()), "same_actions": bool((m.actions_b == m.actions_r).all())}
# shortfall and drift from raw step cash flows; path statistics of post-action inventory from action strings
S, q = st[..., 0].astype(float), st[..., 2].astype(float) + st[..., 3]
tot = (st[..., 4].astype(float) + st[..., 6] - q * S[:, :1]).sum(1) / N * 1e4
out["shortfall_from_cash_max_abs_bps"] = float(np.abs(tot - ep.shortfall_bps).max())
frac = np.array([0, .1, .1, .25, .25, .5, .5, .5])
A = np.frombuffer("".join(ep.actions).encode(), np.uint8).reshape(len(ep), 50) - 48
share = np.cumprod(1 - frac[A], 1); share[:, -1] = 0
D = (share[:, :49] * np.diff(S, axis=1)).sum(1) / 1000 * 1e4
out["drift_identity_max_abs_bps"] = float(np.abs(D - ep.drift_bps).max())
ep["m"] = (share ** 2).sum(1) / 50
ep["pv"] = 1e8 * (np.exp(.25 / 525600) - 1) * (share ** 2 * (S / 1000) ** 2).sum(1)
# same shocks for all
g = {k: d.sort_values("seed").index.to_numpy() for k, d in ep.groupby(["agent_order", "policy"])}
first = S[next(iter(g.values()))]
out["oracle_paths_identical"] = bool(all(np.array_equal(S[i], first) for i in g.values()))
out["seeds"] = [int(ep.seed.min()), int(ep.seed.max())]
# reported statistics by a different route
bad = {"mean": 0., "cvar95": 0., "sd": 0., "J_0.25": 0., "exposure": 0., "sd_exact": 0.}
for (o, p), i in g.items():
    d, r = ep.loc[i], an[o]["policies"][p]
    x = d.shortfall_bps.sort_values(ascending=False)
    c = x.iloc[:len(x) // 20].mean()
    for k, v, w in (("mean", x.mean(), r["mean"]), ("cvar95", c, r["cvar95"]), ("sd", x.std(), r["sd"]), ("J_0.25", .75 * x.mean() + .25 * c, r["J_0.25"]),
                    ("exposure", d.m.mean(), r["exposure_m"]), ("sd_exact", d.pv.mean() ** .5, an[o]["theory"][p]["sd_exact"])):
        bad[k] = max(bad[k], abs(v - w))
out["statistics_max_abs"] = bad
# headline contrast: point, t interval, and a normal-theory path interval that does not use the bootstrap
out["primary"] = {}
for o in ("before", "random", "after"):
    rule = sel["selected"][o]["risk_aware"]["0.25"]["policy"]
    X = {p: ep.shortfall_bps.to_numpy()[g[o, p]] for p in [rule] + [f"dqn_s{s}" for s in (11, 13, 17, 19, 23)]}
    infl = {}
    J = {}
    for p, x in X.items():
        v = np.sort(x)[-500]; c = np.sort(x)[-500:].mean()
        J[p] = .75 * x.mean() + .25 * c
        infl[p] = .75 * (x - x.mean()) + .25 * (v + np.maximum(x - v, 0) / .05 - c)  # influence function of J
    d = np.array([J[p] - J[rule] for p in X if p != rule])
    s = (np.mean([infl[p] for p in X if p != rule], 0) - infl[rule]).std() / 100
    h = 2.7764451 * d.std(ddof=1) / 5 ** .5
    rep = an[o]["vs"]["risk_aware_tuned"]["dqn_replicate_average"]["J"]["0.25"]
    out["primary"][o] = {"d": d.mean(), "path_ci95": [d.mean() - 1.96 * s, d.mean() + 1.96 * s], "t95": [d.mean() - h, d.mean() + h], "reported": [rep["d"], rep["path_ci95"], rep["between_training"]["t95"]], "reading": an[o]["reading"]}
# selection really is the validation argmin, and never touched evaluation seeds
ok = []
for o, f in sel["selected"].items():
    for fam, d in f.items():
        for l, r in d.items():
            t = tun[(tun.agent_order == o) & ((tun.eta == 0) | (fam == "risk_aware"))]
            ok.append(abs(((1 - float(l)) * t["mean"] + float(l) * t.cvar95).min() - r["J"]) < 1e-9)
out["selection_is_validation_argmin"] = [sum(ok), len(ok)]
json.dump(out, open(sys.argv[7], "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
