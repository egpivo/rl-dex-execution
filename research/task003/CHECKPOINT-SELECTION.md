# Can checkpoints be selected on a tail-aware criterion? Feasibility only

**Are intermediate checkpoints available? No.** `dqn_train.py` keeps the best state in memory and saves one file per run (line 137). All 23 `.pt` files found locally and on the compute host are final networks. The public log archive was listed, not opened; its only file besides the README is a log tarball.

**So risk-aware selection within a run needs that run to be repeated.** The 24 candidate states per run (every 500 of 12,000 episodes) were discarded. Repeating a run is new training and is not authorized. The change itself would be small: save each state, score it afterwards.

**Is the 50-path block adequate? Not for tails.** With 50 paths, CVaR95 is the average of 2 paths. Resampling the Task 002 results for the six networks of each ordering (`feasibility.py`, 2,000 repeats):

| Paths | Paths in the tail | Sampling SD of a network's CVaR95 | Best of six picked at lambda = 0.25 | Average loss from a wrong pick |
|---:|---:|---:|---:|---:|
| 50 | 2 | 14-16 bps | 46-78% | 0.6-1.2 bps |
| 200 | 10 | 7-8 | 57-97% | 0.1-0.4 |
| 500 | 25 | 4-5 | 68-100% | 0-0.3 |
| 2,000 | 100 | 2.1-2.5 | 89-100% | 0-0.1 |
| 5,000 | 250 | 1.4-1.6 | 98-100% | below 0.05 |

Ranges are across orderings. These six networks differ a lot in the tail, which makes ranking easy. States within one run may be closer together, and 24 candidates are more than six, so these rates are optimistic for that use.

**Proposed design, if ever authorized**

1. Save all 24 states per run. Drop any that fails to complete.
2. Screen on 500 validation paths, keep the best four on J at the fixed lambda.
3. Decide among the four on 5,000 other validation paths, under the forced-completion rule used for evaluation.
4. Repeat for every run; never choose between runs. Report every run.
5. Evaluate once on paths 530,000-539,999. Blocks 510,000-529,999 are used.
6. Comparators: the same runs selected on the mean, and the inventory-aware rule frozen in Task 003.
