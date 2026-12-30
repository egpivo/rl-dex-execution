# Task 009 protocol: TWAP with fewer purchases

Written before any path in 660,000-669,999 was simulated and before any sliced TWAP was run except in unit tests. No training.

## Question

The paper's TWAP buys at every step and pays gas each time. Task 008 found that at constant fees most of the rule's advantage over it is gas. How much advantage is left against a TWAP that chooses how often to trade?

## Benchmarks (`SlicedTwap`)

N purchases at steps floor(50 k / N). N in 1..25, 30, 40, 50.

- **Same actions (G)**: the paper's TWAP on the slower clock, limited to the rule's action set. N = 50 is the paper's TWAP (unit-tested).
- **Any size (free)**: exactly equal slices, in the better-quoted pool (P), split equally (S), or whichever of the two pools and the equal split has the lowest estimated cost including gas (C). These sizes are **not available to the rule**, so this benchmark has an advantage in execution and a disadvantage in not reacting to when quotes are good.

N (and the route, for free) is tuned for the mean and for J_0.25 on 640,000-649,999, the paths on which both lookahead rules were tuned in Task 008: once at baseline ("frozen") and once in each market ("retuned"). 28 and 84 candidates, against 70 for the rules. Ties: fewer purchases. Selection is committed before evaluation.

## Evaluation: 660,000-669,999, once

The 17 markets and three orderings of Task 008, with its frozen and retuned rules, published lookahead and TWAP, run again on the new paths. The 18 frozen networks are run in the baseline market only.

Gain = benchmark minus quadratic urgency; positive favours quadratic urgency.

- **Primary**: gain over the free sliced TWAP, both tuned for the same criterion, frozen and retuned, on the mean and J_0.25; at baseline and at constant 30 bps. Same reading rule as Task 008 (95% paired path interval).
- Secondary: gain over G; CVaR95; cost components; the linear lookahead and the networks against the free sliced TWAP at baseline.

Whatever the sign, the result goes into the paper next to the comparison with the paper's TWAP. Bootstrap, checks and independent recomputation as in Task 008; for the networks, a rule is better or worse only if the path interval and the t interval over five training runs both exclude 0.

## Extension, made after the first tuning pass and before evaluation

On the tuning paths the free sliced TWAP cost far less than any policy limited to the action set, including the quadratic-urgency rule (agent-last mean about 84 against 103 bps). The action set has no small purchase split across both pools: its only split buys half of what is left. So the comparison above mixes two differences, the schedule and the sizes allowed. To separate them, before evaluation:

- **Free-size rules** (`FreeLookahead`): quadratic urgency and the linear lookahead, same charges, but choosing any purchase in steps of 1% of the order and the cheapest route (pool A, pool B, or the split with equal marginal cost). One coefficient each, 70 values, the Task 008 grids. At the last step they buy what is left. An optimum at the top of a grid is recorded and the grid extended before evaluation.
- **Route O** for the sliced TWAP: as C with the same cost-minimizing split. Free TWAP is now tuned over four routes, 112 candidates.

All tuned on 640,000-649,999 at baseline (frozen) and in each market (retuned). Added **primary** comparison: free-size quadratic urgency against the free sliced TWAP and the free-size linear lookahead, same criteria, markets and reading rule. The original primary comparison stays. The networks stay limited to the action set; no network with other actions exists.

**Grid extension, before evaluation.** Free-size quadratic urgency, J_0.25, constant 100 bps, was at the top of its grid in all three orderings. The twelve chi values that Task 008 added in that market were added here.
