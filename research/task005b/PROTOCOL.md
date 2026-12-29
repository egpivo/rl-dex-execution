# Task 005B protocol: volatility stress for frozen policies

Written before any path in 600,000-609,999 was simulated. The analysis code was tried on development seeds 40,000-49,999, with rules standing in for the networks.

## Evidence used

E1 daily realized variance, Bybit ETH/USDC, `e1_daily_vol_bybit.csv` in research-kb at `ce807657`, SHA-256 `05ac81ba...cd75`. **No human has independently reviewed E1.**

- 948 UTC days, 2024-01-01 to 2026-08-05. 940 pass the quote-quality rule. **885 of those also have a valid volatility** (at least 95% of one-minute returns valid). "885 eligible days" elsewhere means these.
- `sigma_day = sqrt(365 x RV_day)`: one-minute returns, 365-day year, the simulator's convention. RV is scaled to 1,439 returns, not 1,440, which lowers sigma by 0.035%. Not corrected.
- `recompute_e1.py` rebuilds the series from raw quotes with separate code. **Gate: the 885 days and the RMS must match before the runs.**

## Scenarios

| | Volatility in the episode |
|---|---|
| S0 | 0.5 |
| S1 | constant `sigma_RMS = sqrt(mean(sigma_day^2))` = 0.677665 |
| S2 | one of the 885 daily values, drawn with replacement per episode, constant within it |

- S1 and S2 have the same expected variance over the draw. The realized S2 average differs slightly and is reported.
- The draw uses its own generator (seed 20261231), independent of the shocks. A seed gives the same standard normal, noise and priority draws in every scenario and for every policy.
- **Information.** No policy receives sigma. The networks see a trailing 20-step realized volatility from past prices. The rules use no volatility input. No forward model is involved; the rollout planner, which does use sigma, is not evaluated.
- This is not return replay, jump calibration or intraday clustering.

## Policies

Frozen, not retuned: 18 networks (`../task003/checkpoints.sha256`), published lookahead (kappa 16), Task 003 retuned lookahead (kappa 21), Task 003 inventory-aware rule, TWAP. All three orderings. This measures **transfer**. It says nothing about policies re-optimized for higher volatility.

## Analysis

- Mean, CVaR95, J_0.25, mean squared inventory, forced purchase, cost components, ranking by mean and by J_0.25.
- Primary contrasts: S1 - S0 (scale) and S2 - S1 (heterogeneity), for each policy and for the average network minus each rule. Agent-last and J_0.25 are primary.
- Uncertainty, kept apart:
  - **paths**: paired bootstrap of episodes, 4,000 draws; in S2 an episode carries its volatility draw;
  - **training**: t interval over five replicates;
  - **empirical volatility**: 7-day moving-block bootstrap of the calendar series. For S1, everything is also run at the 2.5% and 97.5% points of sigma_RMS. For S2, episodes are reweighted by how often their day is drawn.
- The Task 003 reading rule is applied within each scenario: better only if both the path and the run interval exclude 0. This is a decision rule, not a joint 95% confidence region.
- In S2, CVaR95 of the pooled episodes is primary. The average CVaR95 within volatility deciles is reported beside it.
- Share of steps at which the networks' volatility input exceeds its 99.9% point under S0, the training volatility.
- Expected in advance: drift dispersion grows with sigma for every policy, so larger tails in S1 are not a finding by themselves. Differences between policies are.
