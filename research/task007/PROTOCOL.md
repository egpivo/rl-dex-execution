# Task 007 protocol: continuation-cost theory, volatility mixture, order size

Written before any path in 610,000-639,999 was simulated. Frozen networks; no training. Descriptive of one simulator.

## A. Theory and what it predicts

If a trade of q costs `alpha q + beta q^2`, buying R' in l equal parts is optimal and costs `alpha R' + beta R'^2 / l`. So a one-step rule should minimize

`cost now + alpha R' + beta R'^2 / l`.

The paper's rule keeps `chi R'^2 / l` and **leaves out `alpha R'`**: it treats the fee and quote cost of the remaining units as zero, so waiting looks free. With bps of notional and an even pace over H steps, the rule waits no longer than it should only if

`chi = beta + alpha H / 2`, `beta = 1e4 Q / y` for one pool.

This comes from the first-order condition with continuous trade sizes, one pool, constant alpha and no price risk. At Q/y = 5%, beta = 500. The base fee alone (alpha = 30) gives 1250. The frozen mean-tuned values 1381 to 2209 correspond to alpha of 35 to 68 bps. That is a consistency check made after seeing those values, not a test.

**Predictions that can fail:**

- P1. With the linear part restored and both coefficients tuned at Q/y = 5%, the tuned chi falls well below the frozen values, toward 500 or less, and alpha is positive.
- P2. Across order sizes, the retuned chi of the original rule is a line in Q/y with a positive intercept, not proportional to Q/y.
- P3. So scaling chi in proportion to Q/y does worse than the intercept form `chi = chi_5% + 1e4 (Q/y - 5%)` away from 5%.

## B. Rules

`CL:alpha:chi` in `src/sim/continuation.rs`; alpha = 0 is the quadratic-urgency rule (unit-tested).

| Name | alpha | chi at order size Q | Tuned on |
|---|---|---|---|
| fixed | 0 | frozen chi_5% | nothing new |
| proportional | 0 | chi_5% x (Q/y)/5% | nothing new |
| intercept | 0 | chi_5% + 1e4 (Q/y - 5%) | nothing new |
| retuned | 0 | tuned in each cell | each cell |
| full, scaled | tuned at 5% | tuned at 5%, x (Q/y)/5% | 5% cell only |
| full, retuned | tuned | tuned | each cell |
| full, untuned | 30 (base fee) | 1e4 Q/y | nothing |

Frozen chi_5% (first, randomized, last): mean 2209, 2209, 1381; J_0.25 3452, 2762, 2762 (rounded; code uses eta 384/384/240, 600/480/480 times 5.7533). Also run: published lookahead (kappa 16), TWAP, all 18 networks.

## C. Order size

Q in {5, 10, 25, 50, 100} against 1000 in one pool: 0.5, 1, 2.5, 5, 10%. Horizon 50 and all market parameters unchanged; the market's own shocks are the same at every size.

- **Fixed gas:** 2 X per pool touched. Gas in bps of notional is then ten times larger at 0.5% than at 5%.
- **Proportional gas:** 2 X x Q/50. Gas in bps is held constant, so size acts only through price impact and fees.

Nine cells (they share Q = 50), three orderings.

The networks see order size only through three quoted-slippage inputs and gas. Other sizes are therefore out of distribution, and their results are **transfer**, not what learning could do at that size. With proportional gas the gas input also moves.

**Tuning.** Seeds 620,000-629,999, forced completion, objectives mean and J_0.25. alpha = 0: chi = 50 x 1.1^k, k = 0..57 (50 to about 11,400). Full rule: alpha in 0, 10, ..., 120 by chi in 0 and 50 x 1.35^k, k = 0..16. An optimum at the top of a grid is recorded and that grid extended by the same step before selection. Ties: smaller chi, then smaller alpha. Selection is committed before evaluation.

**Extension, made after the first tuning pass and before evaluation.** The full rule hit the top of its grid (2.5%, agent-last, J_0.25), so four chi values were added above it, for every cell. The alpha = 0 rule hit the *bottom* of its grid at 0.5% (chi = 50), which this protocol had not foreseen; left alone, "retuned" would not be the best available and regrets would be too small. Eleven values from 1 to 45 were added for every cell, and chi = 0 (already run) was admitted. The first pass already shows P2 failing at small sizes; P3 is still evaluated as written.

**Evaluation.** Seeds 630,000-639,999, once.

- Main quantity: regret of each unretuned rule, its criterion minus that of the retuned rule in the same cell. Primary: mean objective, proportional gas, agent-last, proportional against intercept scaling at 0.5, 1, 2.5 and 10%.
- P3 holds in a cell if the paired path interval of (proportional minus intercept) lies above 0. "Close to retuned" means regret below 1 bp.
- P2 is judged by the tuned chi: least squares line of chi on Q/y, reported with the value at the smallest size against the proportional prediction.
- Average network minus each rule, with path and training-run intervals and the earlier reading rule: better only if both exclude 0.

## D. Volatility mixture

Seeds 610,000-619,999. S1: constant 0.6777. S2: one of the 885 daily Bybit volatilities per episode, drawn with replacement (generator seed 20261234), constant within it. Same source file and hash as Task 005B; **no human has reviewed E1**.

Rules frozen at 5%: quadratic urgency (mean and J_0.25), inventory-aware, published, TWAP; all networks; and, as secondary, the full rule tuned in C at 5%. Primary: S2 minus S1 change in (average network minus quadratic urgency), and the S2 comparison itself, agent-last, on the mean and J_0.25. No retuning.

## Uncertainty

Paired bootstrap of whole paths, 4,000 draws, CVaR recomputed in each; t interval over five training runs. No multiplicity correction. Checks: cost components add to shortfall, all orders complete, replayed network actions reproduce the bridge's shortfall, and point estimates and intervals are recomputed by separate code.
