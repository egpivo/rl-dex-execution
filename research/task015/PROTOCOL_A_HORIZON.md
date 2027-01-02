# Task 015, protocol A: execution horizon

**Status: approved by the author on 2026-12-31, subject to the section "Final step", which was added and reviewed on the same day. Frozen before any code was written or run.** No horizon other than 50 steps has been simulated with any policy of this project.

## Question

Eq. (13) of the paper, chi = beta + alpha H/2, was read off results at H = 50. With alpha and beta fixed there, does it give a *useful* coefficient at horizons it has not seen? Useful means: about as cheap as a coefficient tuned at that horizon. Beating an unchanged coefficient is not enough.

## The relation

Costs are in bps of order notional; u and r are shares of the order. Buying u costs alpha u + beta u^2. At step t = 0, ..., H-1 the rule adds chi (r-u)^2 / l, where l = H - t - 1 is the number of steps left after this one. The first-order condition is alpha + 2 beta u = 2 chi (r-u)/l. On the even schedule u = 1/H, r = (H-t)/H and r - u = l/H, so (r-u)/l = 1/H for every l >= 1, and chi = beta + alpha H/2.

One step is one minute at every horizon. H is the number of steps, in the relation and in the simulator. alpha and beta are estimated by the rule that keeps the linear charge: score plus alpha r' + chi' r'^2 / l, with r' = r - u. There the same condition gives chi' = beta.

**Assumption under test:** alpha and beta do not change with H. The derivation also assumes continuous sizes, one pool, full recovery between purchases, and no fixed gas.

## Final step

At the last step, t = H - 1, no step is left and l = 0. The charge chi (r-u)^2 / l is then **not evaluated**: the code takes a separate branch and never divides by l. No small constant, clipping or substitute value is used. This is the existing behaviour at H = 50 and it is the same at every horizon:

1. For l >= 1 the rule minimizes the estimated cost now, including gas, plus the charge.
2. At l = 0 it minimizes the estimated cost now, including gas, plus the terminal charge of the published lookahead, 2% of the outside value of what would be left. That charge only ranks the actions. It is not the urgency charge, it does not depend on chi, and it is not added to the reported cost.
3. If anything is left after that action (more than 1e-9 of the asset), the market's forced completion buys it in the same step, half in each pool, at the prices then quoted, with fees and gas. This is part of the reported cost. The largest of the eight actions buys half of what is left, so forced completion is a normal part of the last step.

With nothing left (at most 1e-9) the rule does nothing. A step count outside 0, ..., H - 1 is an error that stops the program, in release builds too.

## Registered coefficients

Source: `research/task007/results/selection.json`, cell `fixed_50`, mean objective. These integers are used as they stand and will not be changed. Machine-readable copy: `predictions.json`.

| Ordering | alpha | beta | H = 15 | H = 30 | H = 50 | H = 90 |
|---|---:|---:|---:|---:|---:|---:|
| Agent-first | 60 | 744.687 | 1195 | 1645 | 2245 | 3445 |
| Randomized | 70 | 408.608 | 934 | 1459 | 2159 | 3559 |
| Agent-last | 40 | 744.687 | 1045 | 1345 | 1745 | 2545 |

## Coefficients compared

All use the quadratic-urgency rule with the original eight actions.

| Name | Coefficient | Role |
|---|---|---|
| P, predicted | Table above | Tested |
| U, unchanged | 2262.9628, 2262.9628, 1700.1974 at every H: tuned at H = 50 on the same Task 007 paths as alpha and beta | Primary comparator |
| O, retuned | Best on this experiment's tuning paths, at each H and ordering | Primary benchmark ("oracle"). It is the best on the grid and the tuning paths, not the true optimum |
| S, proportional | U x H/50 | Rival |
| F, paper value | 2209.28, 2209.28, 1380.8 | Secondary |

## Market, paths, tuning

Baseline market, simulated Gaussian prices, order of 5% of a pool, gas 2 X, forced completion, three orderings. Only H changes. No network is run.

- H = 15, 30, 90 are the test. H = 50 is run as a check of the code and of known results, and does not count toward the outcome.
- Tuning: seeds 720,000-729,999. Grid of Tasks 008 to 011: 0, 1, 2, 5, 10, ..., 45, then 50 x 1.1^k, k = 0..57. Lowest mean wins; ties go to the smaller chi. If the best value is at the top, twelve further steps of 1.1 are added once.
- Evaluation: seeds 800,000-839,999 (40,000 paths), once, after the selection is committed and pushed. All coefficients use the same paths within a cell. The same seeds are used at every horizon, so horizons are not independent. Task 007 used 10,000 paths; four times as many halve the intervals, because U's regret at H = 90 may lie close to the threshold.

## Primary analysis

Regret of a coefficient = its mean cost minus that of O on the same paths. Nine test cells: H = 15, 30, 90 by three orderings.

One family of 39 normal intervals from paired standard errors, at 5%/39 two-sided (z = 3.220):

- regret of P, regret of U, U minus P, and regret of S, in each of the nine cells (36);
- S minus P in the three cells at H = 15 (3). Only there do P and S differ much: P is 1.76, 1.38 and 2.05 times S, against 1.07 to 1.32 at H = 30 and 0.83 to 0.87 at H = 90.

The intervals treat the tuned coefficients as given.

**Practical threshold: 1.0 bps**, the "close to retuned" margin of Task 007.

| P in a cell | Condition |
|---|---|
| Useful | Upper end of P's regret below 1.0 |
| Materially wrong | Lower end of P's regret above 1.0 |
| Undetermined | Otherwise |

| Power of a cell to test P, judged by U | Condition |
|---|---|
| Informative | Lower end of U's regret above 1.0 |
| Flat | Upper end of U's regret below 1.0 |
| Undetermined | Otherwise |

If O is still at the top of the grid after its one extension, the cell is flagged and P cannot be called useful there, nor the cell flat.

**Outcome, first line that applies**

| Outcome | Condition | What may be said |
|---|---|---|
| Not supported | At least one cell materially wrong | Eq. (13) with fixed alpha and beta fails to give useful coefficients at the horizons and orderings named |
| Supported | All nine cells useful, at least one informative cell at H = 15 and at least one at H = 90 | In this simulator, coefficients computed from the relation at 50 steps cost at most 1 bps more than coefficients retuned at 15, 30 and 90 steps |
| Partly tested | All nine cells useful, at least one informative cell, but not at both H = 15 and H = 90 | The same, only for the horizons with an informative cell; the others are named as untested |
| Uninformative | All nine cells useful and all nine flat | The coefficient hardly matters over this range; no predictive claim |
| Unresolved | Anything else | Reported by cell, no predictive claim |

**Attached to "supported" or "partly tested", always:**

1. *Which side was tested.* The cost curve may be flat on one side, so a prediction far too large could still pass. For each informative cell, give the lowest and highest grid value within 1.0 bps of the tuned best on the tuning paths, as multiples of O, and say whether the cell is bounded on both sides. "Bounded above": from some grid value above O and no larger than 2 x O, every grid value up to 2 x O costs more than 1.0 bps above the tuned best on the tuning paths. "Bounded below": from some grid value below O and no smaller than O/2, every grid value down to O/2 does. If O = 0, the band is given in absolute values and the cell counts as not bounded below.
2. *Whether proportionality does as well.* The data separate Eq. (13) from simple proportionality only if S is not useful in at least one cell and the interval of S minus P lies wholly above 0 in at least one ordering at H = 15. That sentence gives the size of S minus P and the label of S. Otherwise it must say that the data do not separate them. If that interval lies wholly below 0 in any ordering, the report says that proportionality did better there.
3. *Not allowed:* "the best coefficient follows Eq. (13)", or that the relation is confirmed. The test is about cost.

U minus P is the direct comparison with an unchanged coefficient. It is reported in every cell and does not enter the outcome: beating U is not evidence that P is useful.

## Flat objectives and coarse grids

- Selection on tuning paths makes O slightly worse than the true best, so P's regret can be negative. It is reported as it is.
- The two grid neighbours of each predicted value are evaluated on the tuning paths as part of the grid; their regret is reported, because cost curves in earlier tasks had bumps of about 0.5 bps between neighbours.
- For each cell: the set of grid values within 0.5 and 1.0 bps of the tuned best on the tuning paths, and whether P and U lie inside.
- alpha was tuned in steps of 10 bps and beta in steps of 35%. `predictions.json` gives the range of predictions if both move one step in the same direction. It is descriptive and cannot rescue a failed prediction.
- The ratio of P to O is reported but is not a criterion, because a flat objective makes O imprecise.

## Also reported

Mean costs of all five coefficients, in all twelve cells; the share of U's regret that P removes, in informative cells; F against O, uncorrected; cost components, number of purchases and the forced share, since forced completion matters more at H = 15.

## Checks before evaluation

- At H = 50 on seeds 630,000-639,999, `CL:0:2262.9628` and `CL:0:2209.28` give the same rows as the stored Task 007 episodes (`fixed_50_episodes.csv`, SHA-256 9d11495c...). The stored file is checked against its hash first.
- The policy's horizon comes from the environment. It is now fixed at 50 in several places, and with a longer episode the step count would wrap around silently. The policy must stop with an error unless the number of steps left lies between 0 and H - 1, in release builds too.
- At 15, 30 and 90 steps, on seeds 30,000-30,499 only: every order completes, episodes have H steps, and l runs from H - 1 to 0. No evaluation seed is touched before the evaluation.
- Tests at H = 15, 30, 50 and 90 cover the first and last step, the independence of the last action from chi, exact completion, inventory left for forced completion, and invalid step counts. They are run in a release build as well.
- In the evaluation too, every order must complete; the analysis stops otherwise.
- Separate code recomputes estimates and intervals.

## Not allowed

No change of coefficients, grid, seeds, threshold or labels after registration. No second evaluation. A technical failure is reported, and the same configuration may be restarted only if no result was seen.
