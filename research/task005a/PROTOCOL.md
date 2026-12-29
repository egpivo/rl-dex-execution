# Task 005A protocol: what makes the inventory term work?

Written before any path in the blocks below was simulated. The code had been run only on development seeds (30,000-30,999).

## Candidates

Published score plus one extra charge, with x' the share of the order left after the action and l = H - t - 1:

    (eta/1e4) Q S_t c f(x') g(l),   zero at l = 0

| | g = 1/l | g = w(l) = (l+1)(2l+1)/(6lH) |
|---|---|---|
| f = x' | **LI** | **LW** |
| f = x'^2 | **QI** | **QW** (Task 003 rule) |

- eta is in bps of order notional. All forms keep the published term `kappa rho S R'/l` and the published terminal charge at l = 0.
- **Scale.** c makes the average marginal charge, `mean over l=1..H-1 of f'(l/H) g(l)`, equal across forms along a uniform run-down. This gives c = 2.5175 (LI), 1.3004 (LW), 5.7533 (QI), 1 (QW). Tuning removes most of the remaining dependence on scale.
- **Nested.** eta = 0 is the published rule in every form.
- **Redundant.** LI equals the published rule with `kappa' = kappa + c eta/(1e4 rho)`. It is tuned as a one-parameter family, not as a grid of duplicates. The unit tests check this identity and that QW reproduces Task 003.

## Tuning

Validation paths 540,000-549,999. For each ordering:

1. **Coarse.** LW, QI, QW: 41 kappa x 17 eta (the Task 003 grid), 697 candidates each. LI: 697 values of kappa from 0 to 174.
2. **Fine**, once per objective, 81 candidates around the coarse optimum. Two-parameter forms: nine kappa in steps of 0.5 starting at max(0, kappa* - 2), times eta* x {0.6, 0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.35, 1.5}. LI: kappa* - 1 to + 1 in steps of 0.025.

Every form gets the same number of candidates. If a coarse optimum lies at the top of the eta or kappa grid, that axis is doubled before the fine step and this is recorded. Failed candidates (non-finite or incomplete) are excluded and listed. Ties: smaller eta, then smaller kappa.

**Extension, made during tuning and before evaluation.** The coarse optimum of QI, agent-first, J_0.25, fell at the top of the grid (eta = 640). The eta axis was extended with 800, 960 and 1280 for all three two-parameter forms and all orderings, and LI received the same number of new candidates (kappa 174.25 to 204.75), so every form has 820 coarse candidates.

Objectives: **J_0.25 (primary)** and the mean (secondary). Each form is tuned separately for each.

## Evaluation

Paths 550,000-559,999, once, after the selection is committed. Also run unchanged: published rule (kappa 16), Task 003 rules (retuned kappa 21; inventory-aware), TWAP. No network is run. All policies share shocks.

## Analysis

Paired path bootstrap, 4,000 draws, CVaR recomputed. For each ordering, among rules tuned for J_0.25:

- quadratic minus linear, at each time profile; w(l) minus 1/l, at each inventory form; the interaction (QW - LW) - (QI - LI);
- six pairwise differences in J_0.25, mean and CVaR95.

A difference is reported as established if its 95% path interval excludes 0. There are many comparisons and no multiplicity correction, so differences below 0.5 bps are called negligible whatever their interval. Agent-last is primary. The quadratic form is not assumed to win.

**Mechanism, descriptive only:** remaining inventory by step; mean squared inventory; cost components; forced purchase; number of trades; share bought in the last five steps; and the timing gain, i.e. the quantity-weighted best marginal quote (gap plus fee) minus its average over the episode's steps. Quotes react to the policy's own trades, so none of these identifies a cause.

**Exposure-matched comparison, on the coarse validation table, exploratory:** the lowest mean cost each form reaches at a given mean squared inventory. If one form is cheaper at equal exposure, its gain is not only lower exposure.
