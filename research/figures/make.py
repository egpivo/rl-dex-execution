"""make.py BASELINE_DATA_DIR OUTDIR: every figure of the manuscript, in one style, from committed results (no new runs).

BASELINE_DATA_DIR is amm-lab's data/rl_equilibrium (original networks). One policy has one color, line, and marker in every figure.
"""
import csv, json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/rl_equilibrium"))
from common import bootstrap_ci  # noqa: E402

B, OUT = Path(sys.argv[1]), Path(sys.argv[2])
W = 6.27  # text width in inches: figures are included at scale 1
INK, MUTED, GRID, GRAY = "#191919", "#5c5c5c", "#e4e4e4", "#9a9a9a"
DQN, LOOK, TWAP, QUAD, AWARE = "#2a78d6", "#eb6834", "#1baf7a", "#4a3aa7", "#b3206e"
DOT = (0, (1, 1.2))
DASH = (0, (4, 2))
T = {"before": "Agent-first", "random": "Randomized", "after": "Agent-last"}
RUNS = [f"dqn_s{s}" for s in (11, 13, 17, 19, 23)]
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "mathtext.fontset": "stixsans", "pdf.fonttype": 42,
    "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
    "axes.titlelocation": "left", "axes.titlecolor": INK, "axes.edgecolor": "#b5b5b5", "axes.linewidth": .6, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.major.width": .6, "ytick.major.width": .6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .5, "axes.axisbelow": True,
    "legend.frameon": False, "lines.linewidth": 1.6, "hatch.linewidth": .5})


def rows(name):
    return list(csv.DictReader(open(B / name)))


def load(task):
    return json.load(open(ROOT / f"research/{task}/results/analysis.json"))


def save(fig, name, ax=None, ncol=5):
    fig.tight_layout(w_pad=1.2, h_pad=1.2)
    if ax is not None:
        h, l = ax.get_legend_handles_labels()
        fig.legend(h, l, loc="upper center", ncol=ncol, bbox_to_anchor=(.5, .01), handlelength=2.0, columnspacing=1.2)
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", pad_inches=.02, metadata={"CreationDate": None})
    plt.close(fig)


def horizontal(ax, labels):
    ax.grid(False, axis="y")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", left=False, labelcolor=INK)
    ax.set_yticks(range(len(labels)), labels)
    ax.set_ylim(len(labels) - .45, -.6)


def market():
    fig = plt.figure(figsize=(W * .93, 4.0)); ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100); ax.set_ylim(0, 72); ax.axis("off")

    def box(x, y, w, h, title, body="", c=INK, fill="white", dash=False, align="center"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1", fc=fill, ec=c, lw=.9, ls=DASH if dash else "-", zorder=2))
        ax.text(x + w / 2, y + h - 1.5, title, ha="center", va="top", fontsize=8, fontweight="bold", color=c, zorder=3)
        ax.text(x + (w / 2 if align == "center" else 1.5), y + h - 5.3 - 2.9 * title.count("\n"), body, ha=align, va="top", fontsize=6.8, color=INK, linespacing=1.35, zorder=3)

    def arrow(p, q, c=MUTED, dash=False, both=False, rad=0):
        ax.annotate("", q, p, arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=c, lw=.9, ls=DASH if dash else "-", mutation_scale=7, shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}"), zorder=1)

    lb, lo = "#eaf2fc", "#f5f5f5"
    box(33, 65, 34, 6, "Oracle (CEX reference price)", fill=lo)
    box(33, 48.5, 34, 12.5, "Dynamic-fee rule", "clipped linear buy and sell fees from own\npool, rival pool, and oracle gap", fill=lo)
    box(33, 27, 15.5, 16, "Pool A", "constant product\nreserves (x, y)\nmid quote p = x/y\ndynamic fees")
    box(51.5, 27, 15.5, 16, "Pool B", "constant product\nreserves (x, y)\nmid quote p = x/y\ndynamic fees")
    box(1, 23.5, 25, 27, "Execution agent\n(network or rule)", "Observes: inventory and time\nleft, oracle price, pool gaps,\nfees, volatility, premia, gas\n\nChooses: wait; buy 10%, 25%,\nor 50% of what is left in\nA or B; or 25% in each", c=DQN, fill=lb, align="left")
    box(74, 30, 25, 10, "Arbitrageur", "closes profitable\nCEX–AMM gaps", fill=lo)
    box(37.5, 11.5, 25, 10, "Noise traders", "route by effective\nexecution cost", fill=lo)
    box(74, 4, 25, 19, "Agent-first step", "1. agent trades\n2. noise orders route\n3. arbitrageur responds\n4. oracle advances\n5. fees update\n6. next state", c=MUTED, dash=True, align="left")
    ax.add_patch(FancyBboxPatch((31, 25.5), 38, 19, boxstyle="round,pad=0,rounding_size=1", fc="none", ec=GRAY, lw=.8, ls=DASH, zorder=1))
    arrow((50, 65), (50, 61))
    arrow((47.5, 48.5), (47.5, 44.5)); arrow((52.5, 44.5), (52.5, 48.5))
    ax.text(46.5, 46.5, "fees", fontsize=6.8, color=MUTED, ha="right", va="center", style="italic"); ax.text(53.5, 46.5, "pool state", fontsize=6.8, color=MUTED, va="center", style="italic")
    ax.plot([67, 86.5], [68, 68], color=MUTED, lw=.9, zorder=1); arrow((86.5, 68), (86.5, 40))
    arrow((69, 35), (74, 35), both=True)
    arrow((26, 35), (31, 35), c=DQN)
    ax.text(28.5, 36.6, "action", fontsize=6.8, color=DQN, ha="center", style="italic")
    arrow((50, 21.5), (50, 25.5))
    ax.plot([66, 66, 13.5], [25.5, 7.5, 7.5], color=MUTED, lw=.9, zorder=1); arrow((13.5, 7.5), (13.5, 23.5))
    ax.text(40, 4.3, "next state and observation", fontsize=6.8, color=MUTED, ha="center", style="italic")
    fig.savefig(OUT / "market.pdf", bbox_inches="tight", pad_inches=.02, metadata={"CreationDate": None}); plt.close(fig)


def inventory():
    a = load("task002"); t = np.arange(50)
    fig, ax = plt.subplots(1, 3, figsize=(W, 2.2), sharey=True)
    for x, o in zip(ax, T):
        I = a[o]["inventory"]; m = lambda k: 100 * np.mean([I[r][k] for r in RUNS], 0)
        x.plot(t, 100 * (1 - t / 50), color=GRAY, lw=.9, ls=DASH, label="Uniform schedule")
        x.fill_between(t, m("p10_remaining"), m("p90_remaining"), color=DQN, alpha=.15, lw=0, label="DQN, 10th to 90th percentile")
        x.plot(t, m("mean_remaining"), color=DQN, lw=1.9, label="DQN, average of five")
        x.plot(t, 100 * np.array(I[a[o]["lookahead_primary"]]["mean_remaining"]), color=LOOK, label="Lookahead")
        x.plot(t, 100 * np.array(I["twap"]["mean_remaining"]), color=TWAP, ls=DOT, label="TWAP")
        x.set(title=T[o], xlabel="Step", xlim=(0, 49), ylim=(0, 100))
    ax[0].set_ylabel("Order still to buy (%)")
    save(fig, "inventory", ax[0])


def size():
    A = load("task007")["cells"]; P = ["prop_5", "prop_10", "prop_25", "fixed_50", "prop_100"]
    L = [("proportional_{}", "Quadratic, proportional coefficient", QUAD, "D", "-", QUAD), ("fixed_{}", "Quadratic, fixed coefficient", QUAD, "D", DASH, "white"), ("published|{}", "Lookahead", LOOK, "s", "-", LOOK), ("twap|{}", "TWAP", TWAP, "^", DOT, TWAP)]
    fig, ax = plt.subplots(2, 3, figsize=(W, 3.7), sharey=True, sharex=True)
    for i, (k, lab) in enumerate((("mean", "Mean shortfall"), ("J", r"Criterion $J_{0.25}$"))):
        for j, o in enumerate(T):
            x = ax[i, j]; x.axhline(0, color=INK, lw=.8)
            for m, l, c, mk, ls, fc in L:
                x.plot(range(5), [A[z][o]["regret"][m.format(k)]["d"] for z in P], color=c, ls=ls, marker=mk, ms=4.2, mec=c if fc == "white" else "white", mew=.9 if fc == "white" else .6, mfc=fc, label=l, clip_on=False, zorder=4 if c == QUAD else 3)
            x.set_xticks(range(5), ["0.5%", "1%", "2.5%", "5%", "10%"])
            if not i: x.set_title(T[o])
        ax[i, 0].set_ylabel(f"{lab}\nabove retuned rule (bps)")
    ax[1, 1].set_xlabel("Order size as a share of one pool's initial reserve")
    save(fig, "size", ax[0, 0], 4)


def final():
    d, ref = {o: {} for o in T}, {}
    for r in rows("m3r_final_paper_seeds.csv"): d[r["agent_order"]][r["seed"]] = float(r["shortfall_bps"])
    for r in rows("m3r_reference_final.csv"): ref.setdefault((r["policy"], r["agent_order"]), {})[r["seed"]] = float(r["shortfall_bps"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 2.0), sharey=True)
    for y, o in enumerate(T):
        for p, l, c, mk in (("dqn", "DQN", DQN, "o"), ("lookahead", "Lookahead", LOOK, "s"), ("twap", "TWAP", TWAP, "^")):
            v = np.mean(list((d[o] if p == "dqn" else ref[p, o]).values()))
            a.scatter(v, y, s=34, color=c, marker=mk, edgecolor="white", linewidth=.6, zorder=3, label=l if not y else None)
            a.text(v, y - .2, f"{v:.1f}", ha="center", va="bottom", fontsize=7.5)
        z = [v - ref["lookahead", o][s] for s, v in d[o].items()]; m = np.mean(z); lo, hi = bootstrap_ci(z, n_boot=4_000)
        print("final", o, round(m, 2), round(lo, 2), round(hi, 2))
        b.plot([lo, hi], [y, y], color=DQN, lw=1.6, solid_capstyle="round"); b.scatter(m, y, s=34, color=DQN, edgecolor="white", linewidth=.6, zorder=3)
        b.text(m, y - .2, f"{m:+.1f}".replace("-", "−"), ha="center", va="bottom", fontsize=7.5)
    b.axvline(0, color=INK, lw=.8); horizontal(a, list(T.values())); horizontal(b, list(T.values()))
    b.set_xlim(-17.5, 1); b.set_xticks([-15, -10, -5, 0]); a.set_xlim(82, 127)
    a.set(title="(a) Mean shortfall", xlabel="bps"); b.set(title="(b) DQN minus lookahead, paired", xlabel="bps; negative favors the DQN")
    save(fig, "final", a)


def benchmarks():
    R = load("task006")
    fig, ax = plt.subplots(2, 3, figsize=(W, 3.5), sharey=True, sharex="row")
    for i, (k, best, lab) in enumerate((("mean", "QI_mean", "Mean shortfall"), ("J_0.25", "QI_J", r"Criterion $J_{0.25}$"))):
        for j, o in enumerate(T):
            x = ax[i, j]; x.axvline(0, color=INK, lw=.8)
            for y, q in enumerate(("published", "t3_aware", best)):
                for s, d, l, op in (("S0", -.17, "Volatility 0.5 (design)", False), ("S1", .17, "Volatility 0.68 (transfer)", True)):
                    r = R[s][o]["average_minus_rule"][q][k]
                    x.plot(r["t95"], [y + d] * 2, color=DQN, lw=1.3, alpha=.55 if op else 1, solid_capstyle="round", zorder=2)
                    x.scatter(r["runs"], [y + d] * 5, s=6, color=DQN, alpha=.4, lw=0, zorder=3)
                    x.scatter(r["d"], y + d, s=24, marker="o", color="white" if op else DQN, edgecolor=DQN if op else "white", linewidth=1.1 if op else .6, zorder=4, label=l if not y else None)
            horizontal(x, ["Lookahead", "Inventory-aware", "Quadratic urgency"])
            if not i: x.set_title(T[o])
        ax[i, 1].set_xlabel(f"{lab}: DQN minus rule (bps); negative favors the DQN")
    save(fig, "benchmarks", ax[0, 0])


def ladder():
    v = {}
    for r in rows("final_ladder.csv"): v.setdefault(r["policy"], []).append(float(r["shortfall_bps"]))
    for r in rows("m3r_stochastic_planner_final.csv"):
        if r["policy"] == "stochastic_planner": v.setdefault("stochastic_planner", []).append(float(r["shortfall_bps"]))
    for r in rows("m3r_final_paper_seeds.csv"):
        if r["policy"] == "dqn_dynamic_duopoly" and r["agent_order"] == "before": v.setdefault("dqn", []).append(float(r["shortfall_bps"]))
    S = [("twap", "TWAP", TWAP, "^"), ("two_step", "Two-step planner", GRAY, "o"), ("three_step", "Three-step planner", GRAY, "o"), ("stochastic_planner", "Stochastic planner", GRAY, "o"), ("lookahead", "Lookahead", LOOK, "s"),
         ("q_learner", "Tabular learner, 450 states", GRAY, "o"), ("q_learner_fine", "Tabular learner, 1,440 states", GRAY, "o"), ("dqn", "DQN", DQN, "o"), ("clairvoyant", "Hindsight reference", INK, "o")]
    fig, ax = plt.subplots(figsize=(W * .8, 2.6))
    for y, (p, l, c, mk) in enumerate(S):
        m = np.mean(v[p]); lo, hi = bootstrap_ci(v[p]); op = p == "clairvoyant"
        ax.plot([lo, hi], [y, y], color=c, lw=1.6, solid_capstyle="round", zorder=2)
        ax.scatter(m, y, s=30, marker=mk, color="white" if op else c, edgecolor=c if op else "white", linewidth=1.1 if op else .6, zorder=3)
        ax.text(hi + .8, y, f"{m:.1f}", va="center", fontsize=7.5); print("ladder", p, round(m, 1))
    horizontal(ax, [s[1] for s in S]); ax.set_xlim(74, 118); ax.set_xlabel("Mean implementation shortfall (bps)")
    save(fig, "ladder")


def behavior():
    R = [r for r in rows("m3_fine_actions.csv") + rows("m3_dqn_actions.csv") if r["mode"] == "DynamicDuopoly"]
    def curve(p, col, edges, keep, hit):
        z = [(float(r[col]), r["action"] in hit) for r in R if r["policy"] == p and keep(r)]
        return [np.mean([h for g, h in z if lo <= g < hi]) for lo, hi in zip([-1e9] + edges, edges + [1e9])]
    fig, ax = plt.subplots(1, 2, figsize=(W, 2.1))
    for p, l, c, mk in (("dqn", "DQN", DQN, "o"), ("lookahead", "Lookahead", LOOK, "s")):
        k = dict(color=c, marker=mk, ms=4.5, mec="white", mew=.6, label=l, clip_on=False)
        ax[0].plot(100 * np.array(curve(p, "min_oracle_gap_bps", [-20, -5, 5, 20], lambda r: float(r["remaining_frac"]) > 1e-6, {"0"})), **k)
        ax[1].plot(100 * np.array(curve(p, "buy_fee_gap_bps", [-10, -2, 2, 10], lambda r: r["action"] in set("123456"), set("135"))), **k)
    ax[0].set_xticks(range(5), ["< −20", "−20 to −5", "−5 to 5", "5 to 20", "> 20"]); ax[1].set_xticks(range(5), ["< −10", "−10 to −2", "−2 to 2", "2 to 10", "> 10"])
    ax[0].set(title="(a) Waiting", xlabel="Best pool's gap to the oracle (bps)", ylabel="Steps with no purchase (%)", ylim=(30, 90))
    ax[1].set(title="(b) Routing", xlabel="Buy fee of pool A minus pool B (bps)", ylabel="Purchases sent to pool A (%)", ylim=(0, 100))
    save(fig, "behavior", ax[0])


def trajectories():
    fig, ax = plt.subplots(1, 3, figsize=(W, 2.2), sharey=True)
    for x, (t, s) in zip(ax, (("(a) DQN wins", 30409), ("(b) DQN loses", 30138), ("(c) Tie", 30266))):
        for p, l, c in (("dqn", "DQN", DQN), ("lookahead", "Lookahead", LOOK)):
            r = sorted(rows(f"m3_traj_{p}_{s}.csv"), key=lambda r: int(r["step"]))
            x.plot([int(z["step"]) for z in r], [2 * float(z["remaining_after"]) for z in r], color=c, drawstyle="steps-post", label=l, zorder=3)
        o = np.array([float(z["oracle_price"]) for z in r])
        x.plot(range(len(o)), 5 + 90 * (o - o.min()) / (o.max() - o.min()), color=GRAY, lw=.8, alpha=.8, label="Oracle price (not to scale)", zorder=2)
        x.set(title=t, xlabel="Step", xlim=(0, 49), ylim=(0, 102))
    ax[0].set_ylabel("Order still to buy (%)")
    save(fig, "trajectories", ax[0])


def preference():
    a = load("task002"); lam = np.array(a["lambda_grid"])
    fig, ax = plt.subplots(1, 3, figsize=(W, 2.2), sharey=True)
    for x, o in zip(ax, T):
        R = a[o]["preference"]["regions"]; d = lambda p, q="dqn": np.array(R[p]["J"][q]) - np.array(R[p]["J"]["lookahead"])
        x.axhline(0, color=LOOK, label="Lookahead (reference)")
        for i, r in enumerate(RUNS): x.plot(lam, d(r), color=DQN, lw=.7, alpha=.45, label=None if i else "DQN, each run")
        x.plot(lam, d("dqn_replicate_average"), color=DQN, lw=1.9, label="DQN, average of five")
        x.plot(lam, d("dqn_original"), color=DQN, lw=1.3, ls=DASH, label="DQN, original network")
        x.plot(lam, d("dqn_original", "twap"), color=TWAP, ls=DOT, label="TWAP")
        x.set(title=T[o], xlabel=r"Weight on the tail, $\lambda$", xlim=(0, 1))
    ax[0].set_ylabel(r"$J_\lambda$ minus lookahead (bps)")
    save(fig, "preference", ax[0])


def frontier():
    a = load("task003"); lam = np.array(a["lambda_grid"])
    S = [("original_published", "Lookahead", LOOK, "-", "s", False), ("original_tuned", "Lookahead, retuned", LOOK, DASH, "s", True), ("risk_aware_tuned", "Inventory-aware", AWARE, "-", "v", False), ("twap", "TWAP", TWAP, DOT, "^", False)]
    fig, ax = plt.subplots(2, 3, figsize=(W, 4.1), sharey="row")
    for j, o in enumerate(T):
        R, x, y = a[o], ax[0, j], ax[1, j]; P = R["policies"]; name = {"original_published": "lookahead_k16", "twap": "twap", **R["tuned"]}
        x.scatter([P[r]["mean"] for r in RUNS], [P[r]["cvar95"] for r in RUNS], s=11, color=DQN, alpha=.45, lw=0, zorder=3)
        x.scatter(P["dqn_replicate_average"]["mean"], P["dqn_replicate_average"]["cvar95"], s=30, color=DQN, edgecolor="white", linewidth=.6, zorder=5)
        ref = np.array(R["curve"]["risk_aware_tuned"]["J"])
        for i, r in enumerate(RUNS): y.plot(lam, np.array(R["curve"][r]["J"]) - ref, color=DQN, lw=.7, alpha=.45, label=None if i else "DQN, each run")
        y.plot(lam, np.array(R["curve"]["dqn_replicate_average"]["J"]) - ref, color=DQN, lw=1.9, marker="o", markevery=[0], ms=4.5, label="DQN, average of five")
        for k, l, c, ls, mk, op in S:
            x.scatter(P[name[k]]["mean"], P[name[k]]["cvar95"], s=28, marker=mk, color="white" if op else c, edgecolor=c if op else "white", linewidth=1.1 if op else .6, zorder=4)
            y.plot(lam, np.array(R["curve"][k]["J"]) - ref, color=c, ls=ls, marker=mk, markevery=[0], ms=4.5, mfc="white" if op else c, label=l)
        y.axvline(.25, color=MUTED, lw=.7, ls=DOT)
        x.set(title=T[o], xlabel="Mean shortfall (bps)", ylim=(125, 197)); y.set(xlabel=r"Weight on the tail, $\lambda$", xlim=(0, 1), ylim=(-15, 62))
    ax[0, 0].set_ylabel("CVaR$_{95}$ (bps)"); ax[1, 0].set_ylabel("$J_\\lambda$ minus\ninventory-aware (bps)")
    save(fig, "frontier", ax[1, 0], 3)


def priority():
    m = lambda f, **k: np.mean([float(r["shortfall_bps"]) for r in rows(f) if all(r[a] == b for a, b in k.items())])
    A = np.array([[m("m3r_priority.csv", train_order=i, test_order=j, seed_set="test") for j in T] for i in T])
    E = A - np.array([m("m3r_reference.csv", policy="lookahead", agent_order=j, mode="dynamic_duopoly", seed_set="test") for j in T])
    print("priority\n", A.round(1), "\n", E.round(1))
    seq = LinearSegmentedColormap.from_list("s", ["#f1f6fd", DQN]); div = LinearSegmentedColormap.from_list("d", [DQN, "#f4f4f4", LOOK])
    fig, ax = plt.subplots(1, 2, figsize=(W, 2.35), sharey=True)
    for x, G, cm, lim, f, t in ((ax[0], A, seq, (A.min(), A.max()), "{:.1f}", "(a) DQN mean shortfall (bps)"), (ax[1], E, div, (-abs(E).max(), abs(E).max()), "{:+.1f}", "(b) DQN minus lookahead (bps)")):
        im = x.pcolormesh(G, cmap=cm, vmin=lim[0], vmax=lim[1], edgecolor="white", linewidth=2)
        for i in range(3):
            for j in range(3):
                r, g, b, _ = im.cmap(im.norm(G[i, j]))
                x.text(j + .5, i + .5, f.format(G[i, j]).replace("-", "−"), ha="center", va="center", fontsize=8.5, color="white" if .299 * r + .587 * g + .114 * b < .53 else INK)
        x.grid(False); x.set_xticks(np.arange(3) + .5, T.values()); x.set_yticks(np.arange(3) + .5, T.values()); x.set_ylim(3, 0)
        x.tick_params(length=0, labelcolor=INK); x.spines[:].set_visible(False); x.set(title=t, xlabel="Evaluation ordering")
    ax[0].set_ylabel("Training ordering")
    save(fig, "priority")


def sensitivity():
    S = [("m4_lp_adaptation.csv", "frozen", "No LP withdrawal (baseline)"), ("m4_lp_adaptation.csv", "weak", "Weak LP withdrawal"), ("m4_lp_adaptation.csv", "aggressive", "Aggressive LP withdrawal"),
         ("m4_jit_mev.csv", "none", "No searcher (baseline)"), ("m4_jit_mev.csv", "weak", "Weak searcher"), ("m4_jit_mev.csv", "aggressive", "Aggressive searcher")]
    fig, ax = plt.subplots(figsize=(W * .8, 2.0))
    for y, (f, g, l) in enumerate(S):
        P = {}
        for r in rows(f):
            if r["regime"] == g: P.setdefault(r["policy"], {})[r["seed"]] = float(r["shortfall_bps"])
        z = [v - P["lookahead"][s] for s, v in P["dqn"].items()]; m = np.mean(z); lo, hi = bootstrap_ci(z); print("sensitivity", g, round(m, 1))
        ax.plot([lo, hi], [y, y], color=DQN, lw=1.6, solid_capstyle="round"); ax.scatter(m, y, s=30, color=DQN, edgecolor="white", linewidth=.6, zorder=3)
        ax.text(hi + .5, y, f"{m:+.1f}".replace("-", "−"), va="center", fontsize=7.5)
    ax.axvline(0, color=INK, lw=.8); horizontal(ax, [s[2] for s in S]); ax.set_xlabel("DQN minus lookahead, paired (bps); negative favors the DQN")
    save(fig, "sensitivity")


for f in (market, inventory, size, final, benchmarks, ladder, behavior, trajectories, preference, frontier, priority, sensitivity):
    f()
