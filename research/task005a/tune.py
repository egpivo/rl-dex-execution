"""Candidates and selection. Rules: PROTOCOL.md.
tune.py coarse OUT.txt | extend OUT.txt | fine COARSE.csv OUT.txt | select COARSE.csv FINE.csv OUT.json POLICIES.txt"""
import json, sys
import numpy as np
import pandas as pd

K = [*range(33), 36, 40, 44, 48, 52, 56, 60, 64]
E = [0, 5, 10, 20, 30, 40, 60, 80, 100, 120, 160, 200, 240, 320, 400, 480, 640]
O, F, OBJ = ["before", "random", "after"], ["LI", "LW", "QI", "QW"], {"J_0.25": .25, "mean": 0.}


def best(t, o, f, lam):
    d = t[(t.agent_order == o) & (t.form == f) & (t.failed_paths == 0) & np.isfinite(t["mean"]) & np.isfinite(t.cvar95)]
    return d.assign(J=(1 - lam) * d["mean"] + lam * d.cvar95).sort_values(["J", "eta", "kappa"]).iloc[0]


def edges(t):
    out = []
    for o in O:
        for f in F:
            for n, lam in OBJ.items():
                b, d = best(t, o, f, lam), t[t.form == f]
                out += [[o, f, n, a] for a in ("kappa", "eta") if b[a] == d[a].max() > 0]
    return out


cmd = sys.argv[1]
if cmd == "coarse":
    open(sys.argv[2], "w").writelines(f"{o}:{f}:{k:g}:{e:g}\n" for o in O for f in F for k, e in ([(x / 4, 0) for x in range(697)] if f == "LI" else [(k, e) for k in K for e in E]))
elif cmd == "extend":  # eta axis doubled for every form; LI gets the same number of new candidates
    open(sys.argv[2], "w").writelines(f"{o}:{f}:{k:g}:{e:g}\n" for o in O for f in F for k, e in ([(x / 4, 0) for x in range(697, 820)] if f == "LI" else [(k, e) for k in K for e in (800, 960, 1280)]))
elif cmd == "fine":
    t, L = pd.read_csv(sys.argv[2]), []
    print("at upper edge:", edges(t))
    assert not edges(t), "extend the grid first"
    for o in O:
        for f in F:
            for lam in OBJ.values():
                b = best(t, o, f, lam)
                if f == "LI":
                    L += [f"{o}:{f}:{max(0, b.kappa + d):.6g}:0" for d in np.arange(-40, 41) * .025]
                else:
                    L += [f"{o}:{f}:{max(0, b.kappa - 2) + .5 * i:g}:{b.eta * m:.6g}" for i in range(9) for m in (.6, .7, .8, .9, 1, 1.1, 1.2, 1.35, 1.5)]
    open(sys.argv[3], "w").write("\n".join(L) + "\n")
else:
    t = pd.concat([pd.read_csv(p) for p in sys.argv[2:4]])
    sel, pol = {}, []
    for o in O:
        sel[o] = {n: {f: {k: float(b[k]) for k in ("kappa", "eta", "J", "mean", "cvar95", "mean_sq_remaining")} for f in F for b in [best(t, o, f, lam)]} for n, lam in OBJ.items()}
        for n in OBJ:
            pol += [f"{f}_{'J' if n != 'mean' else 'mean'}:{o}:{f}:{sel[o][n][f]['kappa']:g}:{sel[o][n][f]['eta']:g}" for f in F]
        pol += [f"published:{o}:LI:16:0", f"t3_retuned:{o}:LI:21:0", f"t3_aware:{o}:QW:{4 if o == 'before' else 3}:240", f"twap:{o}:twap"]
    json.dump({"candidates": len(t), "failed": int((t.failed_paths > 0).sum()), "selected": sel}, open(sys.argv[4], "w"), indent=1)
    open(sys.argv[5], "w").write("\n".join(pol) + "\n")
    print(json.dumps(sel, indent=0))
