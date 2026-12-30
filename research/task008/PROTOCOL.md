# Task 008 protocol: does the quadratic-urgency rule's advantage depend on the market settings?

Written before any path in 640,000-659,999 was simulated. Rules only: no network is run and nothing is trained. Descriptive of one simulator.

## Question

The rule was developed and tested with dynamic fees at one set of coefficients, one gas cost and one arbitrage speed. Does its advantage over the linear lookahead and TWAP survive elsewhere, and does it need dynamic fees?

## Markets (17), all else at baseline, three orderings each

| Group | Cells |
|---|---|
| Baseline | dynamic fees, base 30 bps, coefficients 0.01 / -0.005 / 0.5, gas 2 X, arbitrage speed 1 |
| Constant fee | 5, 30, 100 bps |
| Fee coefficients | all three x0.5 and x2; each one x0.5 and x2 |
| Low fees | base fee and coefficients all x1/6 (base 5 bps) |
| Agent gas | 0 and 10 X |
| Arbitrage speed | 0.2 and 0.5 |

Constant 30 bps is exactly the dynamic rule with zero coefficients (unit-tested). Arbitrageur gas is unchanged throughout. At speed below 1 the arbitrage draws use the random stream, so shocks are not common with the baseline there; within every cell all policies share shocks.

## Rules

- **Frozen**: coefficients tuned earlier in the baseline market. Quadratic urgency, chi for mean 2209/2209/1381 and J_0.25 3452/2762/2762 (first/randomized/last). Linear lookahead, kappa for mean 20.725/13.1/13.05 and J_0.25 20.725/20.725/20.75 (Task 005A). Published kappa 16. TWAP.
- **Retuned**: both one-parameter rules tuned in each cell, for the mean and for J_0.25, on 640,000-649,999 with forced completion. Quadratic: chi in the Task 007 set (0, 1 to 45, then 50 x 1.1^k, k = 0..57; 70 values). Linear: 70 values of kappa, 0 and 0.5 x 1.1^k, k = 0..68 (0.5 to about 326). If an optimum is at the top of a grid, that grid is extended by the same step and it is recorded. Ties: smaller coefficient. Selection is committed before evaluation.

## Evaluation: paths 650,000-659,999, once

Gain = competitor minus quadratic urgency, in bps; positive favours quadratic urgency.

- **Primary**: (i) frozen like-for-like gain over the linear lookahead, both tuned at baseline for the same criterion, on the mean and J_0.25; (ii) the same after retuning both in the cell; (iii) gain over TWAP, frozen. A gain holds if its 95% paired path interval lies above 0, is reversed if below 0, otherwise is unresolved.
- **Does it need dynamic fees?** Constant 30 bps against baseline: each gain, and the paired change in the gain.
- Secondary: CVaR95, gain over published kappa 16, cost components, and the frozen rule's regret against the retuned one.

Every cell is reported, including reversals. Uncertainty: paired bootstrap of whole paths, 4,000 draws, CVaR recomputed in each; no multiplicity correction across cells. Checks: components add to shortfall, all orders complete, separate code recomputes estimates and intervals.

Known limits: one parameter group moves at a time; TWAP is the paper's, which pays gas at every step, so its gap moves with gas mechanically; retuned results say what the form can do, frozen results what the baseline coefficients do.

**Extension, made after the first tuning pass and before evaluation.** One optimum of 204 was at the top of its grid: quadratic urgency, constant 100 bps, agent-last, J_0.25. Twelve chi values (50 x 1.1^k, k = 58..69) were added in that market for all orderings.
