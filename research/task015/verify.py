"""verify.py A|B RUNDIR: numbers and labels rebuilt without analyze.py or tune.py."""
import csv, json, math, os, sys

X, D = sys.argv[1], sys.argv[2]
R = json.load(open(f"{D}/analysis.json"))
Z = {"A": 3.2199675050, "B": 2.7729212946}[X]
PRED = {"before": (1195, 1645, 2245, 3445), "random": (934, 1459, 2159, 3559), "after": (1045, 1345, 1745, 2545)}
UNCH = {"before": 2262.9628, "random": 2262.9628, "after": 1700.1974}
n, bad = 0, []


def same(what, a, b, tol=1e-7):
    global n
    n += 1
    if not (a == b if isinstance(a, (str, bool)) else abs(a - b) <= tol):
        bad.append((what, a, b))


def read(c):
    x = {}
    for r in csv.DictReader(open(f"{D}/{c}_episodes.csv")):
        x.setdefault((r["agent_order"], r["policy"]), {})[int(r["seed"])] = float(r["shortfall_bps"])
    return x


def pair(x, o, a, b):
    u, v = x[o, a], x[o, b]
    assert u.keys() == v.keys()
    d = [u[s] - v[s] for s in u]
    m = math.fsum(d) / len(d)
    h = Z * math.sqrt(math.fsum((q - m) ** 2 for q in d) / (len(d) - 1) / len(d))
    return m, m - h, m + h


def coef(c, o, p):
    return next(l.strip().split(":")[2:] for l in open(f"{D}/policies_{c}.txt") if l.startswith(f"{p}:{o}:"))


def lowest(c, o, form, col, keep=lambda r: True):
    rows = [r for f in (f"{D}/tune_{c}.csv", f"{D}/tuneext_{c}.csv") if os.path.exists(f) for r in csv.DictReader(open(f)) if r["agent_order"] == o and r["form"] == form and keep(r)]
    return min(rows, key=lambda r: (float(r["mean"]), float(r[col])))


if X == "A":
    lab, sep = {}, {}
    for i, h in enumerate((15, 30, 50, 90)):
        x = read(f"h{h}")
        for o in PRED:
            r = R["cells"][f"h{h}"][o]
            same((h, o, "P"), float(coef(f"h{h}", o, "P")[2]), PRED[o][i])
            same((h, o, "U"), float(coef(f"h{h}", o, "U")[2]), UNCH[o])
            same((h, o, "S"), float(coef(f"h{h}", o, "S")[2]), UNCH[o] * h / 50, 1e-5)
            same((h, o, "O"), float(coef(f"h{h}", o, "O")[2]), float(lowest(f"h{h}", o, "CL", "eta")["eta"]), 1e-5)
            q = {}
            for k in ("P-O", "U-O", "S-O", "U-P", "S-P"):
                q[k] = pair(x, o, *k.split("-"))
                for v, w in zip(q[k], ("d", "lo", "hi")):
                    same((h, o, k, w), v, r[k][w])
            for p in "PUOSF":
                same((h, o, p, "mean"), math.fsum(x[o, p].values()) / len(x[o, p]), r["level"][p]["mean"])
            t = sorted((float(q["eta"]), float(q["mean"])) for f in ("tune", "tuneext") if os.path.exists(f"{D}/{f}_h{h}.csv") for q in csv.DictReader(open(f"{D}/{f}_h{h}.csv")) if q["agent_order"] == o)
            m = min(v for _, v in t)
            b = min(k for k, v in t if v == m)
            e = b == t[-1][0]
            same((h, o, "edge"), e, r["retuned_at_upper_edge"])
            up, dn = [v - m > 1 for k, v in t if b < k <= 2 * b], [v - m > 1 for k, v in t if b / 2 <= k < b]
            same((h, o, "above"), any(all(up[i:]) for i in range(len(up))), r["tuning_curve"]["bounded_above"])
            same((h, o, "below"), b > 0 and any(all(dn[:i + 1]) for i in range(len(dn))), r["tuning_curve"]["bounded_below"])
            for w in (.5, 1.):
                k = [k for k, v in t if v - m <= w]
                same((h, o, w, "low"), min(k), r["tuning_curve"][f"within_{w}"]["lowest"])
                same((h, o, w, "high"), max(k), r["tuning_curve"][f"within_{w}"]["highest"])
            same((h, o, "F"), float(coef(f"h{h}", o, "F")[2]), 1380.8 if o == "after" else 2209.28)
            same((h, o, "F-O"), pair(x, o, "F", "O")[0], r["F-O"]["d"])
            use = lambda q: "materially wrong" if q[1] > 1 else "useful" if q[2] < 1 and not e else "undetermined"
            w = "informative" if q["U-O"][1] > 1 else "flat" if q["U-O"][2] < 1 and not e else "undetermined"
            for k, v in (("P_label", use(q["P-O"])), ("S_label", use(q["S-O"])), ("power", w)):
                same((h, o, k), v, r[k])
            if h != 50:
                lab[h, o] = (use(q["P-O"]), w)
                sep[h, o] = (use(q["S-O"]), q["S-P"])
    P, W = [v[0] for v in lab.values()], [v[1] for v in lab.values()]
    inf = {h for (h, _), v in lab.items() if v[1] == "informative"}
    if "materially wrong" in P:
        out = "not supported"
    elif set(P) != {"useful"}:
        out = "unresolved"
    elif {15, 90} <= inf:
        out = "supported"
    elif inf:
        out = "partly tested"
    else:
        out = "uninformative" if set(W) == {"flat"} else "unresolved"
    same("outcome", out, R["outcome"])
    same("informative", ",".join(sorted(f"h{h}" for h in inf)), ",".join(R["informative_horizons"]))
    s15 = {o: sep[15, o][1] for o in PRED}
    same("separated", any(v[0] != "useful" for v in sep.values()) and any(q[1] > 0 for q in s15.values()), R["separated_from_proportional"])
    same("proportional better", ",".join(o for o, q in s15.items() if q[2] < 0), ",".join(R["proportional_better_at_15"]))
else:
    x = read("fee")
    for o, r in R["cells"].items():
        for p, form, col, zero in (("quad", "CL", "eta", "kappa"), ("lin", "LI", "kappa", "eta"), ("fquad", "FL", "eta", "kappa"), ("flin", "FL", "kappa", "eta")):
            b = float(lowest("fee", o, form, col, lambda r: float(r[zero]) == 0)[col])
            same((o, p, "coef"), float(coef("fee", o, p)[1 if col == "kappa" else 2]), b, 1e-5)
        s = min((r for r in csv.DictReader(open(f"{D}/tune_fee.csv")) if r["agent_order"] == o and r["form"] == "SL"), key=lambda r: (float(r["mean"]), int(r["eta"]), r["kappa"]))
        same((o, "slices"), ":".join(coef("fee", o, "slices")), f"SL:{s['kappa']}:{s['eta']}")
        for k, v in r["compare"].items():
            q = pair(x, o, *k.split("-"))
            for a, w in zip(q, ("d", "lo", "hi")):
                same((o, k, w), a, v[w])
            same((o, k), "favours the rule" if q[1] > 0 else "favours the alternative" if q[2] < 0 else "unresolved", v["reading"])
        for p in r["level"]:
            same((o, p, "mean"), math.fsum(x[o, p].values()) / len(x[o, p]), r["level"][p]["mean"])
print(n, "numbers and labels compared;", len(bad), "differ", *bad[:12], sep="\n")
sys.exit(bool(bad))
