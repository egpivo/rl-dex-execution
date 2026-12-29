# Task 003 protocol: inventory-risk-adjusted lookahead

Written before any validation or evaluation path was simulated. Before this
file, the new code had been run only on development seeds 30,000-30,299 (a few
parameter pairs, and stand-in rules in place of networks, to check that the
pipeline works) and in unit tests.

## Question

Does a transparent rule that prices inventory risk match or beat the frozen
DQN networks on a mean-tail criterion, for each priority ordering?

    J_lambda = (1 - lambda) E[IS] + lambda CVaR95(IS)

Primary: lambda = 0.25. Also 0, 0.5, 0.75, 1 and the curve on [0, 1]. Lambda is
a preference scenario chosen after Task 002 and before Task 003 evaluation. It
is not a calibrated investor preference and was not fixed before the project.
CVaR95 is the mean of the worst 5% of paths.

## Rules compared

State at decision t: oracle S_t, remaining R_t, order Q = 50, H = 50, R' = units
left after the candidate action, l = H - t - 1, rho = 0.02.

- **Original lookahead** (`LookaheadPolicy`, unchanged):
  premium over S_t + gas + kappa rho S_t R'/l for l >= 1, and rho S_t R' at l = 0.
- **Risk-aware lookahead** (`RiskAwareLookahead`): the same score plus
  (eta/1e4) Q S_t (R'/Q)^2 w(l), w(l) = (l+1)(2l+1)/(6 l H), w(0) = 0.
  eta is in bps of order notional: the charge for holding the whole order for
  the whole horizon. eta = 0 is the original rule.
- **TWAP** and the **frozen DQN networks**: the original network and all five
  replicates per ordering. Hashes: `checkpoints.sha256`.

eta (a parameter inside the rule) is not lambda (the evaluation preference).
Action space, market, observations and forced-terminal completion are unchanged.

## Paths

| Block | Seeds | Use |
|---|---|---|
| Validation | 510,000-519,999 | choose kappa and eta only |
| Evaluation | 520,000-529,999 | one final run of frozen policies |

Neither block was used before. Task 002 paths (500,000-509,999) are used only
for the checkpoint-selection feasibility study. A given seed gives every policy
the same oracle path, noise draws and priority draws (common random numbers).

## Selection

- Grid: `config.json`, 41 kappa x 17 eta. It contains the published kappa = 16
  and the earlier validated kappa = 8. The original rule is tuned on the same
  kappa grid with eta = 0. Rationale for eta: Task 002 suggests mean-tail
  trade-offs worth tens of bps per unit of mean squared inventory, so the grid
  runs from negligible to dominant.
- Objective: J_0.25 on validation, per ordering and family. Ties: smaller eta,
  then smaller kappa.
- A candidate with any non-finite shortfall or incomplete order is excluded and
  listed. All candidates are kept in the tuning table.
- If a chosen kappa or eta is the largest in the grid, that axis is extended by
  doubling until the choice is interior, before evaluation, and recorded.
- Secondary, reported separately: each family retuned for each other lambda.
- `selection.json` is committed before evaluation paths are simulated.

Imbalance to disclose: the rules are tuned on J over 10,000 paths; the networks
were selected on the mean over 50 paths. This favours the rules. The published
kappa = 16 is reported next to the tuned rules.

## Statistics

- Paired bootstrap of whole paths, 4,000 draws, CVaR recomputed in each draw.
- Training variability: t interval over five replicates. It holds the training
  paths fixed, so variability from training paths is not measured.
- Runs and paths are never pooled as independent observations. The average of
  network-specific CVaR is primary; the CVaR of the equal-weight mixture is
  reported separately.

## Reading rule, fixed now

For each ordering, difference d = average J_0.25 of the five replicates minus
J_0.25 of the tuned risk-aware rule.

- **Rule better**: path interval and training interval both above 0.
- **DQN better**: both below 0.
- **Unresolved**: anything else. This is not evidence of equivalence.

Agent-last is the primary ordering. No multiplicity correction is applied.
