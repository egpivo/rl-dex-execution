# Task 009: schedules with fewer purchases, and rules without the action set

17 markets x 3 orderings, 10,000 new paths each (660,000-669,999). No training. Selection was committed before evaluation. Tables: `results/tables.txt`. The free-size rules and route O were added to the protocol after the first tuning pass and before evaluation; the reason is in `PROTOCOL.md`. No human or independent model has reviewed this round.

## Baseline means (bps), each policy tuned for the mean

| | Agent-first | Randomized | Agent-last |
|---|---|---|---|
| TWAP, every step | 111.8 | 113.1 | 123.6 |
| TWAP in the action set, tuned N | 92.5 | 102.5 | 112.9 |
| Linear lookahead | 100.4 | 102.1 | 113.6 |
| Quadratic urgency | 85.8 | 91.7 | 102.3 |
| Average network | 89.2 | 98.0 | 98.9 |
| **Equal slices, any size** | 86.4 | 86.2 | 84.1 |
| Linear lookahead, any size | 91.2 | 88.4 | 85.7 |
| **Quadratic urgency, any size** | 80.5 | 83.0 | 86.8 |

## Findings

1. **With the same actions, quadratic urgency beats the tuned schedule everywhere** when both are retuned: 51 of 51 cells, mean 3.3 to 33.6 bps, J_0.25 2.0 to 35.0. Frozen: 50 and 47 of 51.
2. **The action set costs more than any difference between policies in it.** It has no small purchase split across both pools. Without it the rule improves by 5.2 / 8.6 / 15.4 bps.
3. **Nine to twenty equal slices of free size beat the average network** by 2.8 / 11.8 / 14.7 bps (path and run intervals exclude 0), and beat the discrete rule except agent-first. The networks cannot make these purchases, so this is not learning against rules.
4. **Free-size quadratic urgency against equal slices, retuned:** lower mean in 36 of 51 cells, lower J_0.25 in 45, lower CVaR95 in all 51. At baseline the mean gain is 5.9 / 3.1 / -2.7. Agent-last the schedule has the lower mean in 13 of 17 markets, by up to 10.2 bps.
5. **Free-size quadratic against linear urgency:** ahead on the mean in 42 of 51 cells (retuned); behind by 1.1 at baseline agent-last. On CVaR95 it is ahead in only 20 of 51 and behind in 25.
6. The network results of Task 006 repeat on these paths: -3.4 agent-last, +3.4 and +6.3 in the other orderings, against the mean-tuned rule.

This supersedes the TWAP comparison of Task 008, whose schedule trades at every step.

## Open

A network trained with split purchases of free or finer sizes. Without it the paper cannot say what learning adds once the action set is not the constraint. That needs training and a separate decision. Free-size rules at other order sizes and volatilities are also untested.

## Checks

Cost components add to shortfall within 2e-9 bps on 13.4 million episodes; every order completes; replayed network actions reproduce the bridge's shortfall within 1e-9; a separate program recomputed 18,657 numbers and none differed. Unit tests: 50 slices in the action set is the paper's TWAP; the split matches a fine grid search; free-size purchases are multiples of 1% and complete the order. Raw data: deepfrk `~/rl-dex-task009/r`, hashes in `results/data.sha256`; not yet in the cold archive.
