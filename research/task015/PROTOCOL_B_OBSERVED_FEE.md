# Task 015, protocol B: observed-form fee specification

**Status: reviewed, awaiting the author's approval. Nothing implemented or run.**

A small supplementary experiment. "Observed-form fee specification" means that the *form* and three numbers of the fee come from one week of one pool. It is **not an empirical calibration**: depth, order size, order flow, arbitrage and prices stay simulated, the real pool has concentrated liquidity, and its fee parameters change between weeks. The rule was inferred from swaps, not read from the contract. Three of the six sampled weeks fit this form closely, with minimum fees of 3.25, 3.80 and 4.25 bps; the author chose December 2025.

## Fee

Source: `research/task005/onchain-fee/results.json`, week from 2025-12-08, Aerodrome Slipstream WETH/USDC on Base. Fitted values 325.03 ppm, 2.9987 ppm per tick, cap 550.00 ppm; the line is within 5 ppm of every usable swap (51% of swaps).

    fee = min(325 + 3 x d, 550) ppm,   d = |tick now - average tick over the last ten minutes|

- Same fee for buys and sells; no oracle, inventory or rival term; each pool uses its own price only.
- Price is the pool's mid price before fees. The history restarts with every episode.
- tick = ln(price) / ln(1.0001), not rounded to an integer. Rounding would move the fee by at most about 0.03 bps.
- The fee lies between 3.25 and 5.50 bps and reaches the cap at d = 75.

**Timing in the simulator.** One step is one minute. The fee of step t is set before anyone trades in that step and holds for all trades in it, as for every fee in this simulator; on chain it can change between swaps. Trades of step s take place at minute s and the pool price then stays until minute s + 1. Let k(t) be the tick before the trades of step t. The average over the ten minutes before step t is the mean of k(t-9), ..., k(t). For negative steps k is the starting tick, because both pools start at the outside price. This keeps d small in the first minutes of an order.

## Market and policies

Baseline market except the fee: simulated Gaussian prices, volatility 0.5, 50 steps, order of 5% of a pool, gas 2 X, forced completion, three orderings. No network is run. Tuned TWAP is left out.

| Policy | Actions | Grid |
|---|---|---|
| Quadratic urgency | Eight (`CL:0:chi`); free sizes (`FL:0:chi`) | The 70 values of protocol A |
| Linear urgency | Eight (`LI:kappa:0`); free sizes (`FL:kappa:0`) | The 70 values of Task 011 |
| Equal slices | Free sizes (`SL:{P,S,C,O}:N`): better pool, equal split, cheapest, cheapest with cost-minimizing split | The 28 N of Task 011, each route |

Free sizes are steps of 1% of the order, as in Tasks 009 and 011.

All are tuned for the mean, on seeds 740,000-749,999, with the edge rule of protocol A. Ties go to the smaller coefficient; for equal slices, to fewer purchases, then the route's letter. Evaluation: seeds 750,000-759,999, once, after the selection is committed and pushed.

## Analysis

Nine comparisons of mean cost, alternative minus quadratic urgency, paired by path, normal intervals at 5%/9 two-sided (z = 2.773):

1. eight actions, against linear urgency, three orderings;
2. free sizes, against linear urgency, three orderings;
3. free sizes, against equal slices, three orderings.

Each is reported as favouring the rule, favouring the alternative, or unresolved. There is no overall pass or fail.

**Expectation, stated in advance.** The fee stays between 3.25 and 5.5 bps, and the nearest market already tested is a constant 5 bps (Task 009). Expected differences are therefore roughly those values: 8.8, 7.2, 7.0 for (1); 3.1, 2.5, 0.6 for (2); 4.0, 1.8, -1.6 for (3), in the order agent-first, randomized, agent-last. Other paths were used there, so agreement is described, not tested.

Also reported: mean levels, and the distribution of d and of the fee paid, to show how often the fee moves; and the share of steps at the cap, by ordering. On chain 2% of usable swaps were at the cap. In the simulator it may be more, because a first purchase of 10% of the order moves a pool by about 100 ticks.

## Checks before evaluation

The fee matches a separate hand calculation on a fixed price sequence, including the first ten steps, the cap and a price that returns to its average. With slope zero and a minimum of 500 ppm it gives the same rows as the stored constant 5 bps episodes of Task 009 on seeds 660,000-669,999 (`const_5_episodes.csv`, SHA-256 5dab2b3f...). The fee is computed as ppm divided by 1,000,000, so that this comparison can be exact. The average never uses a price after the decision.

## Not allowed

No change of fee parameters, grids, seeds or comparisons after registration. No second evaluation. No further fee specification.

# Exploratory figure: advantage against fee response

Uses stored results only. No run, no new number.

| Points (multiple of the three fee coefficients) | Experiment | Tuning / evaluation seeds | Raw files |
|---|---|---|---|
| -2, -1, -0.5 | Task 011, `neg_double`, `neg_one`, `neg_half` | 690,000 on / 700,000 on | All hashes matched on 2026-12-31 |
| 0, 0.5, 1, 2 | Task 009, `const_30`, `a_all_half`, `base`, `a_all_double` | 640,000 on / 660,000 on | All 17 evaluation files matched on 2026-12-31 |

Same market otherwise, same grids (that of the -2 market was extended once), both sides tuned in each cell, 10,000 paths. The multiple 0 is a constant 30 bps.

Rules for the figure:

- Two panels, linear urgency and tuned TWAP, mean cost, eight actions, 95% pointwise bootstrap intervals as stored.
- Different markers for the two experiments, and no line joining any points.
- Task 009's low-fee market is left out because it also scales the minimum fee.
- The caption says: exploratory; negative multiples mean fees that deter arbitrage; assembled after all values were known; two experiments on different simulated paths; the multiple changes three coefficients together, and fees are clipped, so the points are separate markets and not a dose-response curve. A note says that in Task 011 the selection was not committed before evaluation, because a file copy failed, and that its report documents this.
- The point at 1 is the baseline market. Values are not adjusted, pooled or smoothed.
- The figure goes into the decision report. It enters the manuscript only if the author approves.
