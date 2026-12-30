# Task 010 protocol: networks that can split small purchases

**Status: approved by the owner on 2026-12-30, before any training. The owner left the choice of machine open; see Compute.** Only 500-episode speed tests existed before this, and their files were deleted.

## Question

Task 009 found that the eight actions cost more than any difference between policies limited to them, and that equal slices of free size beat the networks. The networks could not make such purchases. What does learning add once they can?

## Action sets (`src/sim/action_sets.rs`)

| Name | Actions | Purpose |
|---|---|---|
| original | the eight | existing networks |
| split | the eight, plus 10% and 25% of what is left, half in each pool (10) | smallest change that allows a small split |
| sizes | 0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 30, 50, 100% of the order, or all that is left if less, by the cheapest estimated route (15) | nearly the freedom of the free-size rules. Routing is given, not learned |

Everything else is unchanged: observation, reward, two hidden layers of 64, optimizer, exploration, replay, 12,000 episodes, training paths 1,000,000-1,011,999, terminal penalty in training. The training script is the original file, unmodified; only the simulator's action set differs. The last feature is still the previous action divided by the number of actions. On the original set the new code gives a network identical, bit for bit, to the unmodified script (500-episode test on instai).

**Runs:** 2 sets x 3 orderings x framework seeds 11, 13, 17, 19, 23 = 30. Every run is kept and reported. No run is repeated, extended or tuned because of its result. A run that crashes for a technical reason is restarted with the same seed and logged.

## Choice of checkpoint

- **Primary:** as in the original, lowest mean over 50 validation paths (20,000-20,049), standard completion. This isolates the action set.
- **Secondary:** the 24 saved networks of each run are scored on 2,000 paths (680,000-681,999) under forced completion; one is chosen for the mean and one for J_0.25. This answers the objection that networks were chosen on few paths. The existing original-set networks have no saved intermediate checkpoints, so they have no secondary version.

## Rules on the same actions

Quadratic and linear urgency restricted to each new set (`SetLookahead`), one coefficient each, the grids of Task 008, tuned for the mean and J_0.25 on 640,000-649,999. Grid edges are extended before evaluation, as before.

## Evaluation: 670,000-679,999, once, baseline market, forced completion

Policies: the 30 new networks (primary and secondary checkpoints), the 15 existing replicates, the rules on all sets, free-size rules, equal slices and the tuned TWAP with their Task 009 coefficients. Checkpoint choices and coefficients are committed first.

**Primary comparisons**, agent-last, mean, primary checkpoints:

1. sizes networks minus original networks: does the wider set help the learner?
2. sizes networks minus free-size quadratic urgency (tuned for the mean).
3. sizes networks minus equal slices (tuned for the mean).

Secondary: the same for the split set, the other orderings, J_0.25 and CVaR95, each network set minus the rules on the same actions, and the secondary checkpoints.

Reading: for networks against a rule, a difference counts only if the path interval and the t interval over five runs both exclude 0. For networks against networks, the path interval and a Welch interval over five and five runs. No multiplicity correction; three comparisons are named as primary.

## What each result would mean for the paper (fixed now)

- Sizes networks beat both free-size quadratic urgency and equal slices: learning adds a measurable amount beyond simple rules here, and the paper reports how much.
- They beat neither, or it is unresolved: the paper says that, for this learner and training budget, a one-coefficient rule or a schedule does as well or better. Unresolved is not equivalence.
- They do worse than the original networks: a larger set can be harder to learn in 12,000 episodes. This would be reported as a training limit, not as evidence against wider action sets. Learning curves are shown in every case.

Whatever the result, the 13.3 bps comparison on the reserved block stays as it is.

## Compute, measured

Training and evaluation run on deepfrk (Apple M1 Ultra, 20 cores, 64 GB), CPU only, under `~/rl-dex-task010`. With 15 runs in parallel, 500 episodes took 18 s there, against 23 s with 14 runs on instai (i5-14600KF). deepfrk is also the dedicated compute host, and the ARM architecture and torch version (2.5.1) are those of the existing networks from Task 002.

| Step | Time |
|---|---|
| 30 training runs, 15 at a time | 20-25 min |
| Scoring 24 checkpoints x 30 runs x 2,000 paths | about 10 min |
| Rule tuning and evaluation | about 5 min |
| Total | about 40 min |

Runs use low priority, and only process ids started here are ever stopped. If the first batch is not done in 25 minutes, the owner is told before the second starts.

## Checks

Replay of network actions in the rule driver must reproduce the bridge's shortfall; cost components add up; all orders complete; estimates and intervals recomputed by separate code.

## Limits

One learner and one architecture; training paths common to all runs; one market, order size and volatility.
