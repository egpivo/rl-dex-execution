# Task 011 protocol: fees that deter arbitrage

Written and committed before any path in 690,000-709,999 was simulated and before any run with a negative fee coefficient. Rules only: **no network is trained or run.** Approved by the owner on 2026-12-30.

## Question

The simulated fee lowers the buy fee of a pool priced below the outside price. The equilibrium fees the paper cites (arXiv:2603.09669, and arXiv:2506.02869 without a price penalty) raise it. Does quadratic urgency still have a lower mean cost than linear urgency and tuned TWAP, with the same eight actions, when the fee responds in the cited direction?

## Markets

All three fee coefficients (own 0.01, rival -0.005, oracle 0.5) are multiplied by the same number; everything else is at baseline (base fee 30 bps, clip 1 to 500 bps, gas 2 X, arbitrage speed 1, volatility 0.5, order 5% of a pool, 50 steps).

| Cell | Multiplier | Coefficients |
|---|---|---|
| `neg_half` | -0.5 | -0.005, 0.0025, -0.25 |
| `neg_one` | -1 | -0.01, 0.005, -0.5 |
| `neg_double` | -2 | -0.02, 0.01, -1 |

Three orderings each (agent first, randomized, last): nine cells. The multiplier reverses the direction of the rule. It does not reproduce the size of the cited fees, which are not calibrated to this market.

## Policies and tuning

Grids, objectives, and tie rules are those of Tasks 008 and 009, unchanged.

| Policy | Candidates per ordering |
|---|---|
| Quadratic urgency, eight actions | chi: 0, 1, 2, 5, 10, ..., 45, then 50 x 1.1^k, k = 0..57 (70) |
| Linear urgency, eight actions | kappa: 0, then 0.5 x 1.1^k, k = 0..68 (70) |
| Tuned TWAP, eight actions | purchases N: 1..25, 30, 40, 50 (28) |
| Quadratic and linear urgency, free sizes | the same 70 each |
| Equal slices, free sizes | the same 28 N with four routes: better pool, equal split, cheapest, cheapest with cost-minimizing split (112) |

- Tuning paths: seeds 690,000-699,999. Each policy is tuned in each cell, once for the mean and once for J_0.25 = 0.75 mean + 0.25 CVaR95, with forced completion. Lowest value wins; ties go to the smaller coefficient or fewer purchases, then the route's letter.
- If an optimum is at the top of an urgency grid, twelve further steps of 1.1 are added to that grid in that market before evaluation, and this is recorded.
- Not retuned, also run: every policy with its baseline coefficients (Task 009), the frozen lookahead (kappa 16), and the every-step TWAP.
- The selection is committed before evaluation.

## Evaluation

Seeds 700,000-709,999, once. Differences are alternative minus quadratic urgency on the same paths; positive favours quadratic urgency. Intervals: 95% percentile bootstrap over whole paths, 4,000 draws, CVaR95 recomputed in each.

**Primary.** Mean cost, eight actions, all policies tuned for the mean in the cell: quadratic urgency against (i) linear urgency and (ii) tuned TWAP. 18 comparisons.

**Reading, fixed in REVISION_PLAN.md before this protocol and unchanged.** The claim holds under deterrent fees if the interval excludes zero in favour of quadratic urgency in all nine cells against each alternative. Any other outcome is reported and limits the claim. If the main comparison reverses, the paper is not submitted to Quantitative Finance before the claim is rewritten.

**Secondary.** J_0.25 and CVaR95; free-size quadratic urgency against equal slices and free-size linear urgency; baseline coefficients; cost components; change across multipliers.

## Checks

All orders complete; components add to the shortfall; each file has every seed once; separate code recomputes estimates and intervals. A failed or incomplete cell is reported, not dropped. Nothing is rerun with other settings after the evaluation paths are seen.
