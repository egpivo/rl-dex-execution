# Task 006: frozen networks against the best one-step rule

**Answer.** Agent-last at the design volatility, the networks still have a lower mean, but the gap to the best simple rule is 3.6 bps, not the 15.2 bps against the published lookahead on the same paths. On J_0.25 the comparison is unresolved. At the empirical volatility scale the mean gap is no longer established. In the other two orderings the rule has the lower mean.

Protocol committed at `fa6fc0d` before the run. Seeds 560,000-569,999, 10,000 paths, no tuning or training. QI is the Task 005A form (quadratic inventory over remaining time), a one-parameter rule.

## Average of five networks minus rule, bps

First interval: paths. Second: training runs. Bold: both exclude zero. Primary comparisons are marked with a dagger.

| | Volatility 0.5 | Volatility 0.678 (transfer) |
|---|---|---|
| **Agent-last** | | |
| Mean, against mean-tuned QI | **-3.6** [-3.8, -3.4] [-4.6, -2.6] † | -0.4 [-0.7, -0.1] [-2.8, +2.1] |
| J_0.25, against J-tuned QI | -1.1 [-1.4, -0.7] [-5.5, +3.4] † | +4.7 [+4.1, +5.3] [-4.3, +13.7] |
| **Agent-first** | | |
| Mean, against mean-tuned QI | **+3.4** [+3.3, +3.6] [+1.5, +5.3] | **+4.4** [+4.2, +4.6] [+2.8, +6.0] |
| J_0.25, against J-tuned QI | +7.5 [+7.1, +7.9] [-0.3, +15.3] | **+9.8** [+9.4, +10.3] [+1.9, +17.8] |
| **Randomized** | | |
| Mean, against mean-tuned QI | **+6.2** [+6.0, +6.3] [+4.0, +8.3] | **+7.8** [+7.6, +7.9] [+5.5, +10.1] |
| J_0.25, against J-tuned QI | **+9.7** [+9.4, +10.1] [+3.5, +16.0] | **+13.4** [+12.9, +13.9] [+4.8, +21.9] |

- At volatility 0.5 agent-last, all five networks beat mean-tuned QI on the mean (2.7 to 4.6 bps); the original network does by 2.0. At 0.678, three of five do and the original does not (+0.8).
- Against J-tuned QI, the agent-last mean gap is larger: -5.6 at 0.5 and -3.4 at 0.678, both established. That rule gives up mean for a better tail.
- The mean-tuned rule has a poor tail agent-last (CVaR95 165 at 0.5), so its J_0.25 is worse than the J-tuned rule's. One rule does not win on both criteria.
- The agent-last gap has the same makeup as before: networks pay a better price before fees (-13.7) and higher fees (+10.5).
- The original agent-first network matches mean-tuned QI on the mean (+0.2), better than every retrained one.

## What this means

1. **The benchmark explains about three quarters of the headline mean saving**: 11.6 of 15.2 bps agent-last disappears when the published rule is replaced by a one-parameter rule tuned for the mean.
2. A learned advantage remains in one ordering, at the training volatility, on the mean.
3. This does not show that learning cannot do better. The networks were selected on 50 paths, under another completion rule, and trained at one volatility. The rules were tuned on 10,000 paths.

## Consequence for the multi-step planner

The planner was proposed to ask whether the remaining advantage is learning or better planning. What remains is now 3.6 bps in one ordering and one volatility. **The planner would refine a small number; it is no longer needed to support the paper's main message.** Recommendation: stop model development here (option D), rewrite the paper around the benchmark result, and keep the planner as future work.

## Limits

- One simulator, one order size and horizon. Two scenarios, three orderings and several contrasts, with no multiplicity correction.
- Unresolved is not equivalence.
- QI was picked as the best of four forms after seeing Task 005A's evaluation. These paths are new to it and to the networks.
- The empirical volatility comes from E1, which no human has independently reviewed.

## Checks

`verify.py`: 360 numbers rebuilt from step records, with path intervals from influence functions instead of the bootstrap; 0 differ. Rollouts and replay agree to 1e-9 bps, and all policies face identical oracle paths. No separate model review was done for this step.

## Added for the manuscript: intervals against TWAP and the published rule

`rules_vs.py`, results in `results/rules_vs.json`. Same paths, bootstrap seed and 4,000 draws; endpoints agree with influence-function intervals to within 7% of a half-width. Descriptive, not in the protocol.

- The J-tuned rule beats TWAP on mean (-19.1 to -23.9 bps) and CVaR95 (-4.8 to -9.7) in every ordering at volatility 0.5, and on both at 0.678.
- **The mean-tuned rule has a worse tail than TWAP** in every ordering: CVaR95 +13.3 agent-last, +2.3 agent-first, +1.6 randomized.

The manuscript that uses these results was reviewed by a separate model on 2026-12-29. It found no wrong number and eight wording or disclosure problems, all corrected.
