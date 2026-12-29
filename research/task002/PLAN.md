# Task 002: training robustness and execution economics

Written and committed before the replicates were trained and before any evaluation path below was simulated. Settings: [config.json](config.json). Owner authorization: Task 002, 2026-12-29.

## Training

- Ten new networks: framework seeds 11, 13, 17, 19, 23 for agent-last and for randomized priority. These are the seeds of the five existing agent-first replicates.
- `dqn_train.py` unchanged, with its default settings: 16-64-64-8 network, Adam 1e-3, 12,000 episodes, replay 200,000, batch 64, target sync every 2,000 steps, terminal penalty 0.02 (Standard rule).
- Selection: original procedure. Every 500 episodes the greedy policy is scored on validation paths 20,000-20,049; the best score is kept.
- **What varies:** the framework seed drives network initialization, exploration and replay sampling. **What does not:** training paths 1,000,000-1,011,999, in the same order, and the validation paths. The spread between runs therefore excludes training-path randomness and understates total training variability.
- The same framework seed is reused across orderings, so runs are independent within an ordering, not across orderings.
- Every run is kept. A run is invalid only if the process fails; a poor result is not a failure.

## Evaluation

- Fresh paths 500,000-509,999 (10,000), forced-terminal completion, dynamic duopoly. Not used before; outside every block listed in `AGENTS.md`.
- Same paths for every policy: original checkpoint, five replicates, lookahead, TWAP, in each ordering. Oracle, noise, arbitrage and ordering draws depend only on the path seed. Noise volumes match; realized routing and arbitrage respond to the policy.
- Lookahead: validation-selected kappa per ordering (16, 8, 16 for first, random, last). kappa 16 is also reported for random because the published table used it.
- The original checkpoint is reported separately and never pooled with the replicates.

## Statistics

- Unit of training evidence: one run, summarized by its average over all paths. Spread: SD, range and a 95% t interval with 4 degrees of freedom. This interval is about the training algorithm on fixed training paths.
- Path uncertainty: bootstrap of complete paths, the same draw for all policies, 4,000 draws, conditional on the networks. Runs x paths are never pooled.
- CVaR95 is the mean of the worst 5% of paths, recomputed in each draw. Replicate averages are averages of run-level statistics, not statistics of pooled episodes.
- Mean-tail criterion J = (1-lambda) mean + lambda CVaR95. Between two policies it is linear in lambda, so there is at most one crossover: `dMean / (dMean - dCVaR)`, inside [0,1] only when the two differences have opposite signs. Report the share of draws with a crossover and its interval among those draws. If the share is below 95%, call it unstable.

## Accounting

- `shortfall = slippage before fees + fees + gas + drift + terminal penalty`. The penalty is zero under forced completion.
- Forced leg: difference of each component between forced-terminal and Standard runs with identical actions. It is a subset of the total, never an addition.
- The largest action trades 50% of what remains, so some residual is almost always forced. Frequency of any forced trade says nothing. Report quantity and the share of paths above 1%, 5% and 10% of the order.

## Inventory diagnostics

- Trajectories, signed and absolute gap to a uniform schedule, mean squared remaining share.
- Exposure and later cost: for all paths, regress cost incurred from step k onward (against the oracle at k, bps of the order) on the share remaining at k, for k = 25 and 40, with controls for the oracle move so far and the best quote at k. **Association only**: remaining inventory is chosen by the policy from the same state.
- Cost split in the worst 5% of paths is outcome-conditioned; it describes the tail and does not identify its cause.

## Not done

No selection of a best run, no change to objective or network, no use of the published final block, no historical replay.

## Compute estimate (recorded before launch)

deepfrk, Apple M1 Ultra, 20 cores, CPU only. Each training run is single-threaded and previously took 10-17 minutes of wall time; ten run in parallel. Evaluation is 18 networks x 10,000 paths, about 90 core-minutes over 10 processes. Expected total: well under one hour. Before launch, a 40-path development smoke test gave byte-identical action, episode and step files on this host and on the laptop.
