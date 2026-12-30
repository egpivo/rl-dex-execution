# Proposed model: inventory-risk regularization

> Update after Task 003: step 0 has been run, with a slightly different penalty weight. See `research/task003/REPORT.md`, which recommends not training this model now. Its validation and evaluation blocks (510,000-529,999) are used.

**Status: design only. Nothing here has been trained or authorized.** Version prefix `dqn-ir`; the published DQN stays the baseline.

Minimize `E[ IS + (eta/H) * sum_t (R_t/Q)^2 ]`, with IS in bps of order notional and `R_t` the inventory left **after** the action at step t.

## Why this term

The published objective is risk-neutral, so nothing in training controls the spread of outcomes. Task 002 shows three things:

1. **The spread is price risk on unbought inventory.** With zero-drift prices, a policy with mean squared remaining share `m` has a drift standard deviation of about `sqrt(2378 * m)` bps (volatility 0.5, 50 one-minute steps). Measured values are within 0.4 bps of that for every policy. Price drift accounts for 74% to 111% of path-level cost variance (covariance shares; other terms can offset), above 90% in all but two DQN cells.
2. **Retraining does not control it.** Across five runs, CVaR95 varies by 53 bps agent-first, 41 randomized and 30 agent-last, while the mean varies by 2 to 5.
3. **The worst tails also involve the deadline.** In the worst 5% of paths the forced purchase costs 2 to 119 bps, depending on the network. Runs with more exposure tend to have worse tails: the correlation between a run's CVaR95 and its `m` is 0.58, 0.94 and 0.91 (first, randomized, last). Five points each: descriptive only.

So the penalty targets the main source of dispersion. It does not directly target a large forced purchase at the deadline, which dominates the worst tail seen (agent-first seed 13).

## Units and scale

- `R_t/Q` is dimensionless and the average is in [0, 1], so **eta is in bps**: the charge for holding the whole order throughout. Retrained DQNs have `m` between 0.20 and 0.59; lookahead 0.31 to 0.37 with kappa 16; TWAP 0.09.
- For a roughly normal cost, `J_lambda = mean + 2.06 * lambda * SD`. Linearizing at SD 27 bps gives `eta ~ 91 * lambda` bps. This is a local slope near `m = 0.31` and assumes normal costs; near TWAP's exposure the slope is about 170. It sets the order of magnitude only. Grid: **eta = 0, 25, 50, 100**.
- Per step the training reward gets `-(eta / 1e4 / H) * (R_t/Q)^2`, before the existing x100 scaling. Reported shortfall never includes it.

## Interaction with the terminal rule

Training charges 200 bps on any unfilled share (Standard rule). Evaluation forces the purchase. Measured cost of the forced leg over the 15 replicates, per unit forced:

| Residual, share of order | Against the current oracle | Against arrival |
|---|---:|---:|
| below 1% | 206-348 | 202-338 |
| 1-5% | 122-126 | 118-130 |
| 5-10% | 115-126 | 128-153 |
| 10-25% | 137-154 | 175-198 |
| above 25% | 181-186 | 264-274 |

bps of the forced quantity, pooled over the five runs of each ordering; the ranges are across orderings. Below 1%, the figure is mostly the fixed gas of two pool transactions (0.8 bps of the order). The arrival column includes price moves, and large residuals occur more often after prices rise, so it is not a cost curve. The flat 200 overcharges small residuals and undercharges large ones that follow a price rise.

**Recommendation: train and evaluate under forced completion.** Two reasons: the network then learns the cost it is scored on, and eta keeps a single meaning. With the Standard rule, eta would also be tuned to offset a terminal charge that is not the one evaluated. The rule change must be its own cell (eta = 0, forced), or its effect would be credited to eta.

## Fair comparator

A DQN with a risk term should face a rule with one. **Risk-aware lookahead**: add `eta_LA * (R_after/Q)^2 * (steps left)/H` to the existing one-step score and tune `(kappa, eta_LA)` jointly. Same information, same actions, same validation paths, same selection criterion. Also report the existing lookahead and TWAP. TWAP is already the low-exposure corner; without a tuned risk-aware rule, any gain could be a gain any front-loaded schedule gives.

## Selection, on validation only

1. The owner fixes one tail weight before any run. Suggested: `lambda = 0.25`, with 0.5 as a declared sensitivity.
2. Checkpoints, eta and the heuristic's parameters are all chosen by `J_lambda` on a **new validation block of 2,000 paths** (510,000-511,999). The original 50 paths give a CVaR from two or three paths, which is unusable.
3. eta is chosen on the average of five runs, never on the best run.
4. One final evaluation on a **fresh block of 10,000 paths** (520,000-529,999). Paths 500,000-509,999 are now used.

## Plan and compute

| Step | Runs | Time on the M1 Ultra host |
|---|---|---|
| 0. Risk-aware lookahead on validation paths | no training | minutes |
| 1. Forced-rule DQN, eta = 0, agent-last | 5 | about 10 min |
| 2. eta = 25, 50, 100, agent-last | 15 | about 20 min |
| 3. Randomized ordering, only if step 2 passes | up to 20 | about 20 min |

Task 002 trained ten networks in ten minutes in parallel. Scoring checkpoints on 2,000 paths instead of 50 adds roughly 24 x 2,000 episodes a run, about 10 minutes each.

**Rules, all fixed before step 0:**

- **Primary criterion:** `J_lambda` at the owner's single tail weight. The sensitivity weight is reported, never used to select.
- **Stop after step 0**, judged on the new validation block only, if the risk-aware lookahead matches or beats the five-run average of the existing DQNs on both mean and CVaR95.
- **Baseline for eta:** the forced-rule network with eta = 0, not the published DQN. The published DQN is reported alongside.
- **Success at step 2**, judged on the fresh final block: average `J_lambda` below both the eta = 0 network and the risk-aware lookahead. Against eta = 0, use a 95% t interval on differences paired by framework seed; against lookahead, a one-sample t interval over the five runs. Both must exclude zero.
- **Between-run spread is descriptive.** With five runs against five, the standard deviation would have to fall by about 60% to be detectable.

## How it could fail

- **It only front-loads.** Savings come from waiting for cheap quotes. A large eta may reproduce TWAP's risk at TWAP's cost.
- **The deadline tail stays.** The penalty is spread evenly over steps, so a small late residual costs almost nothing. The forced training rule, not eta, has to fix that.
- **Run-to-run spread stays.** If it comes from unstable learning, a risk term will not remove it. Five runs measure a standard deviation poorly.
- **Results are tied to the simulated volatility.** The scale above uses 0.5; reference data show 0.60-0.72 and heavier tails.
- **It is not a CVaR objective.** Mean squared inventory is a variance proxy; rare liquidity costs are outside it.
