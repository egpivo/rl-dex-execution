"""tune.py grid|extend|select RUNDIR. Grids, objectives and tie rules are Task 011's; rules in PROTOCOL.md."""
import importlib.util, json, sys
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("t11tune", R / "task011/tune.py")
t = importlib.util.module_from_spec(_s); _s.loader.exec_module(t)
C = "hist"

if __name__ == "__main__":
    D = Path(sys.argv[2])
    if sys.argv[1] == "grid":
        L = [f"{o}:SL:{r}:{n}" for o in t.O for r in "GPSCO" for n in t.N]
        L += [f"{o}:{t.URG[r][2].format(f'{c:.8g}')}" for o in t.O for r in t.URG for c in t.grid(r) if not (r == "flin" and c == 0)]
        (D / "grid.txt").write_text("\n".join(L) + "\n")
    elif sys.argv[1] == "extend":
        e = t.edges(D, C); print("first pass, at upper edge:", e)
        if e:
            (D / "gridext.txt").write_text("".join(f"{o}:{t.URG[r][2].format(f'{t.grid(r)[-1] * 1.1 ** j:.8g}')}\n" for r in sorted({x[0] for x in e}) for o in t.O for j in range(1, 13)))
    else:
        base = {tuple(l.split(":", 2)[:2]): l.split(":", 2)[2] for l in (R / "task009/results/policies_base.txt").read_text().splitlines()}
        g = pd.read_csv(D / f"tune_{C}.csv", dtype={"kappa": str})
        assert (g.failed_paths == 0).all() and len(g) == 3 * (5 * len(t.N) + 279)
        L, sel = [], {o: {} for o in t.O}
        for o in t.O:
            L += [f"{n}:{o}:{base[n, o]}" for n in ("published", "twap")]
            for k, lam in t.OBJ.items():
                for r, (_, col, line) in t.URG.items():
                    b = t.best(t.table(D, C, r, o)[0], lam, [col])
                    sel[o][f"{r}_{k}"] = {"coef": float(b[col]), "value": float(b.J)}
                    L += [f"{r}re_{k}:{o}:{line.format(f'{b[col]:.10g}')}", f"{r}_{k}:{o}:{base[f'{r}_{k}', o]}"]
                for m, rs in (("same", "G"), ("free", "PSCO")):
                    b = t.best(g[(g.agent_order == o) & (g.form == "SL") & g.kappa.isin(list(rs))], lam, ["eta", "kappa"])
                    sel[o][f"{m}_{k}"] = {"route": b.kappa, "n": int(b.eta), "value": float(b.J)}
                    L += [f"{m}re_{k}:{o}:SL:{b.kappa}:{int(b.eta)}", f"{m}_{k}:{o}:{base[f'{m}_{k}', o]}"]
        assert len(L) == 3 * 26
        sel["still_at_upper_edge"] = t.edges(D, C)
        (D / "policies.txt").write_text("\n".join(L) + "\n"); json.dump(sel, open(D / "selection.json", "w"), indent=1)
        print("still at upper edge:", sel["still_at_upper_edge"])
