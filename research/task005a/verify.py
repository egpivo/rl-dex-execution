"""Independent check of both parts. Rebuilds costs from the step records and uses no analysis code.
verify.py a RUNDIR | verify.py b RUNDIR"""
import csv, json, math, sys
from collections import defaultdict
import numpy as np

part, D = sys.argv[1:3]
R = json.load(open(f"{D}/analysis.json"))
bad, n = [], 0


def same(what, a, b, tol=2e-3):
    global n
    n += 1
    if not math.isclose(a, b, abs_tol=tol):
        bad.append((what, a, b))


def load(ep, st):
    """cost per episode from the f32 steps: cash and gas over order notional at the first oracle price"""
    keys = [(r[0], r[1], int(r[2])) for r in csv.reader(open(ep)) if r[0] != "policy"]
    s = np.fromfile(st, "<f4").reshape(len(keys), 50, 12).astype(float)
    cost = ((s[:, :, 4] + s[:, :, 6]).sum(1) / (50 * s[:, 0, 0]) - 1) * 1e4
    q = s[:, :, 2] + s[:, :, 3]
    assert np.abs(q.sum(1) - 50).max() < 1e-3, "every order completes"
    left = np.maximum(50 - np.cumsum(q, 1), 0) / 50
    g = defaultdict(list)
    for i, (p, o, seed) in enumerate(keys):
        g[o, p].append((seed, i))
    return {k: (cost[[i for _, i in sorted(v)]], (left[[i for _, i in sorted(v)]] ** 2).mean()) for k, v in g.items()}


def tail(x):
    return float(np.partition(x, len(x) - len(x) // 20)[len(x) - len(x) // 20:].mean())


J = lambda x: .75 * float(x.mean()) + .25 * tail(x)
if part == "a":
    X = load(f"{D}/episodes.csv", f"{D}/steps.f32")
    for (o, p), (x, m) in X.items():
        r = R[o]["policies"][p]
        for k, v in (("mean", x.mean()), ("cvar95", tail(x)), ("J_0.25", J(x)), ("exposure_m", m)):
            same((o, p, k), r[k], v)
    for o in ("before", "random", "after"):
        for s in ("J", "mean"):
            for pair, r in R[o]["pairs"][s].items():
                a, b = (X[o, f"{f}_{s}"][0] for f in pair.split("-"))
                same((o, s, pair), r["J_0.25"]["d"], J(a) - J(b), 4e-3)
                same((o, s, pair, "mean"), r["mean"]["d"], (a - b).mean())
    sel = json.load(open(f"{D}/selection.json"))["selected"]
    for o in sel:  # reselect from the raw tables
        for name, lam in (("J_0.25", .25), ("mean", 0)):
            for f in sel[o][name]:
                rows = [r for t in ("coarse", "fine") for r in csv.DictReader(open(f"{D}/{t}.csv")) if r["agent_order"] == o and r["form"] == f and r["failed_paths"] == "0"]
                j, e, k = min(((1 - lam) * float(r["mean"]) + lam * float(r["cvar95"]), float(r["eta"]), float(r["kappa"])) for r in rows)
                same((o, name, f, "eta"), sel[o][name][f]["eta"], e, 1e-9)
                same((o, name, f, "kappa"), sel[o][name][f]["kappa"], k, 1e-9)
else:
    T = {}
    for s in ("S0", "S1", "S1lo", "S1hi", "S2"):
        T[s] = X = load(f"{D}/{s}_episodes.csv", f"{D}/{s}_steps.f32")
        acts = {(r["policy"], r["agent_order"], r["seed"]): float(r["shortfall_bps"]) for r in csv.DictReader(open(f"{D}/{s}_actions.csv"))}
        err = max(abs(acts[r["policy"], r["agent_order"], r["seed"]] - float(r["shortfall_bps"])) for r in csv.DictReader(open(f"{D}/{s}_episodes.csv")) if r["policy"].startswith("dqn"))
        print(s, "network rollouts against replay, max bps:", err)
        assert err < 1e-6
        for (o, p), (x, m) in X.items():
            r = R[o]["policies"][s][p]
            for k, v in (("mean", x.mean()), ("cvar95", tail(x)), ("J_0.25", J(x)), ("exposure_m", m)):
                same((s, o, p, k), r[k], v)
        for o in ("before", "random", "after"):
            for q in ("published", "t3_retuned", "t3_aware", "twap"):
                runs = [J(X[o, p][0]) - J(X[o, q][0]) for _, p in sorted(X) if p.startswith("dqn_s") and _ == o]
                assert len(runs) == 5
                h = 2.7764451 * np.std(runs, ddof=1) / 5 ** .5
                r = R[o]["vs_rule"][q][s]["J_0.25"]
                same((s, o, q), r["d"], np.mean(runs), 4e-3)
                same((s, o, q, "t"), r["t95"][0], np.mean(runs) - h, 6e-3)
    for o in ("before", "random", "after"):
        for a, b in (("S0", "S1"), ("S1", "S2")):
            for q in ("published", "t3_retuned", "t3_aware", "twap"):
                f = lambda s: np.mean([J(T[s][o, p][0]) for _, p in T[s] if p.startswith("dqn_s") and _ == o]) - J(T[s][o, q][0])
                same((o, q, a, b), R[o]["vs_rule_change"][q][f"{b}-{a}"]["J_0.25"]["d"], f(b) - f(a), 6e-3)
print(n, "numbers compared;", len(bad), "differ")
for x in bad[:20]:
    print(x)
sys.exit(bool(bad))
