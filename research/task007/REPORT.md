# Task 007: continuation cost, order size, volatility mixture

**Answer.** Scaling the rule's one coefficient in proportion to order size over depth keeps its mean cost within 3.9 bps of a retuned rule from 0.5% to 10% of a pool, when gas scales with the order. It beats the published lookahead and TWAP in every cell, ordering and objective tested. The coefficient is large mainly because the rule leaves out the linear cost of what is still to buy.

Rules and predictions: [PROTOCOL.md](PROTOCOL.md). Selection committed at `7a8949e` before evaluation. 9,585 candidates, none failed. No training. All results are for one simulator.

## Predictions

| | Outcome |
|---|---|
| P1. Restoring the linear cost lowers the tuned chi toward 500, alpha positive | **Supported at 5%.** Mean-tuned chi falls from 1700-2263 to 409-745; alpha is 40 to 70 bps. Agent-first and agent-last stop at 745, not 500 |
| P2. Tuned chi against Q/y is a line with a large positive intercept | **Failed.** At 0.5% the mean-tuned chi is 0 in two orderings (proportional gas) and 278 in the third |
| P3. The intercept form beats proportional scaling | **Failed on the primary test.** Agent-last, proportional is better by 13.1, 6.1 and 1.7 bps at 0.5, 1 and 10%, and equal at 2.5% |

**Why P2 and P3 failed.** They took alpha to be the same at every size. When both coefficients are tuned, alpha falls to 0 at 0.5 and 1%. The predicted relation `chi = beta + alpha H/2`, with beta the tuned chi of the full rule, otherwise holds well at three sizes (exploratory, proportional gas, mean objective):

| Tuned chi / predicted | 0.5% | 1% | 2.5% | 5% | 10% |
|---|---|---|---|---|---|
| Agent-last | 0 / 0 | 230 / 224 | **793 / 1409** | 1700 / 1745 | 2489 / 2607 |
| Agent-first | 278 / 303 | 596 / 552 | 1546 / 1659 | 2263 / 2245 | 3645 / 3473 |
| Randomized | 0 / 0 | 336 / 303 | 1277 / 1553 | 2263 / 2159 | 3012 / 2755 |

It misses at 2.5% agent-last. At the two smallest sizes alpha is 0, so agreement there only says that the two rules coincide. A small order can perhaps wait for quotes near or below the oracle, which would make later units cheap; this was not tested.

## Order size: regret against a rule retuned in each cell

Mean objective, proportional gas, bps, 95% path intervals.

| | 0.5% | 1% | 2.5% | 5% | 10% |
|---|---|---|---|---|---|
| **Agent-last, proportional chi** | +3.9 [+3.5, +4.2] | +0.1 [-0.1, +0.2] | +0.2 [+0.0, +0.3] | +0.2 [+0.0, +0.3] | -0.1 [-0.2, +0.0] |
| fixed chi | +25.1 | +10.5 | +0.4 | +0.2 | +8.9 |
| intercept chi | +17.0 | +6.2 | +0.2 | +0.2 | +1.7 |
| published lookahead | +31.1 | +15.0 | +13.6 | +11.7 | +26.7 |
| TWAP | +51.3 | +39.9 | +24.7 | +21.2 | +19.1 |
| **Agent-first, proportional chi** | +0.2 | +0.1 | +1.4 | 0.0 | +3.1 |
| **Randomized, proportional chi** | +1.2 | 0.0 | +0.1 | -0.1 | +2.7 |

- Worst regret of proportional scaling: 3.9 with proportional gas, 6.2 with fixed gas (both 0.5%, agent-last).
- **On J_0.25 it is less reliable:** up to 7.2 (proportional gas) and 10.1 (fixed gas), both agent-last at 2.5%, where the tuned chi jumps to about 8,000 to 10,000. No simple scaling covers that cell.
- The published lookahead was tuned at 5% and is not rescaled here, so its regret away from 5% partly reflects that.
- At 10% proportional scaling overshoots in two orderings: the tuned chi grows more slowly than Q/y.
- With fixed gas, TWAP costs more than 100 bps extra at 0.5 and 1% because it trades almost every step.
- A version with no tuning at all (alpha 30, chi 1e4 Q/y) has regret of 2 to 13 bps on the mean. The theory gives the form, not a usable value.
- Restoring the linear cost and retuning gains 0.7 to 1.3 bps at 5% and at most 2.2 elsewhere. It explains the rule more than it improves it.

**Networks away from 5% are transfer, out of distribution.** Agent-last, average network minus proportional rule on the mean: +18.7, +9.6, -0.8, **-3.5**, +56.6 bps. The 5% result replicates the 3.6 of Task 006 on new paths. At 10% runs differ so much that most intervals are very wide. This does not show what networks trained at those sizes would do.

## Volatility mixture (S2) with the quadratic-urgency rule

Average network minus the rule, agent-last. First interval paths, second training runs.

| | Constant 0.678 | Daily mixture |
|---|---|---|
| Mean, against mean-tuned | -0.9 [-1.2, -0.6] [-3.4, +1.6] | -0.9 [-1.2, -0.5] [-3.1, +1.4] |
| J_0.25, against J-tuned | +4.9 [+4.3, +5.6] [-4.6, +14.4] | +7.1 [+6.0, +8.2] [-3.8, +18.1] |
| CVaR95, against J-tuned | +29.8 [-2.9, +62.5] runs | **+38.3** [+34.6, +42.0] [+0.2, +76.4] |

- Primary comparisons are unresolved under the mixture, as at constant volatility. Against the J-tuned rule the networks keep a lower mean (-3.3, established).
- Mixing widens the networks' CVaR95 gap by 9.1 and 8.5 bps against the two versions; both intervals exclude 0.
- In the other orderings the rule is better on the mean and on J_0.25.
- Under the mixture the J-tuned rule beats TWAP on the mean (20.7 to 25.0 bps) and CVaR95 (2.6 to 7.6) in all orderings.
- **One earlier claim weakens.** At constant 0.678 with randomized ordering, the J-tuned rule's CVaR95 advantage over TWAP is 0.9 [-0.1, +1.9] here, against 2.0 [1.0, 3.0] in Task 006. The manuscript's "in every ordering and at both volatilities" should be qualified for that cell.

## Limits

One simulator, horizon and asset. Order size is changed with depth fixed, so background flow and arbitrage gas are not rescaled. The grid extension at the lower edge was made after seeing first-pass tuning, before evaluation. Volatility data (E1) have no human review. No multiplicity correction.

## Checks

`verify.py`: 4,833 estimates and interval ends recomputed by separate code, 0 differ. Cost components add up to 2e-9 bps, all orders complete, 1.98 million replayed network episodes match to 5e-10 bps. 30 Rust tests pass. No separate model has reviewed this task.
