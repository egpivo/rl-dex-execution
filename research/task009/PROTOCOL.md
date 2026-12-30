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
