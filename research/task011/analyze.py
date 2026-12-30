"""analyze.py RUNDIR OUT.json. Rules: PROTOCOL.md."""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pandas as pd

_s = importlib.util.spec_from_file_location("t2", Path(__file__).resolve().parents[1] / "task002/analyze.py")
t2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(t2)
D, O, COMP = Path(sys.argv[1]), ["before", "random", "after"], t2.COMP
CELLS = ["neg_half", "neg_one", "neg_double"]
STAT = {"mean": lambda m, c: m, "cvar95": lambda m, c: c, "J_0.25": lambda m, c: .75 * m + .25 * c}
PAIRS = [(f"{a}{t}_{k}", f"{b}{t}_{k}") for k in ("mean", "J") for t in ("re", "") for a, b in (("lin", "quad"), ("same", "quad"), ("free", "fquad"), ("flin", "fquad"), ("free", "quad"), ("quad", "fquad"))]
PAIRS += [(p, f"quadre_{k}") for k in ("mean", "J") for p in ("twap", "published")] + [(f"{r}_{k}", f"{r}re_{k}") for r in ("quad", "fquad") for k in ("mean", "J")]


def one(job):
    c, o = job
    e = pd.read_csv(D / f"{c}_episodes.csv", usecols=["policy", "agent_order", "seed", "shortfall_bps", "terminal_penalty_bps", "completion_rate", "forced_qty_frac", "actions", *COMP])
    e = e[e.agent_order == o]
    chk = {"reconciliation": float((e.shortfall_bps - e[COMP].sum(axis=1) - e.terminal_penalty_bps).abs().max()), "min_completion": float(e.completion_rate.min()), "rows": len(e)}
    g = {p: d.sort_values("seed") for p, d in e.groupby("policy")}
    x = {p: d.shortfall_bps.to_numpy() for p, d in g.items()}
    assert len(x) == 26 and all((d.seed.to_numpy() == range(700000, 710000)).all() for d in g.values())
    bm, bv = t2.boot(x, 4000, 20261238)
    P = {p: (v.mean(), t2.cvar(v)) for p, v in x.items()}
    R = {"policies": {p: {k: f(*P[p]) for k, f in STAT.items()} | {q: d[q].mean() for q in COMP} | {"forced_qty": d.forced_qty_frac.mean(), "steps_traded": 50 - d.actions.str.count("0").mean()} for p, d in g.items()}, "gain": {}}
    for a, b in PAIRS:
        z = R["gain"][f"{a}-{b}"] = {}
        for k, f in STAT.items():
            lo, hi = t2.ci(f(bm[a], bv[a]) - f(bm[b], bv[b]))
            z[k] = {"d": f(*P[a]) - f(*P[b]), "path_ci95": [lo, hi], "reading": "holds" if lo > 0 else "reversed" if hi < 0 else "unresolved"}
    return c, o, R, chk


if __name__ == "__main__":
    out = {"cells": {}, "checks": {}}
    with ProcessPoolExecutor(9) as ex:
        for c, o, r, k in ex.map(one, [(c, o) for c in CELLS for o in O]):
            out["cells"].setdefault(c, {})[o] = r
            out["checks"][f"{c}|{o}"] = k
    for a in ("lin", "same"):
        L = [out["cells"][c][o]["gain"][f"{a}re_mean-quadre_mean"]["mean"]["reading"] for c in CELLS for o in O]
        out[f"primary_{a}"] = {"holds": L.count("holds"), "unresolved": L.count("unresolved"), "reversed": L.count("reversed"), "claim_holds": L.count("holds") == 9}
    json.dump(out, open(sys.argv[2], "w"), indent=1, default=lambda z: z.item() if hasattr(z, "item") else z)
