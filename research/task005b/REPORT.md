# Task 005B: frozen policies under empirically scaled volatility

**Answer.** The networks' mean advantage transfers. Their risk does not: when volatility rises from 0.5 to the empirical RMS of 0.678, the average network's CVaR95 rises by 18 to 25 bps, against 8 to 12 for the lookahead rules. On J_0.25 the agent-last advantage over the published and retuned lookahead is no longer established, and the point estimate against the inventory-aware rule turns from -2.8 to +3.3 bps (both unresolved). Varying volatility between episodes at the same average variance adds little beyond that.

This is **transfer** of policies built at 0.5. It says nothing about policies re-optimized at higher volatility, and nothing about real-world profit. **No human has independently reviewed E1**, the source of the volatilities. Design: [PROTOCOL.md](PROTOCOL.md). Seeds 600,000-609,999.

## Input check

All 948 days were recomputed from the raw Bybit quotes with separate code. Eligibility (940 days), the 885 days with a valid volatility, and every daily value agree (largest relative difference 7e-13), and the raw file's hash matches E1's record. sigma_RMS = 0.6777, with a 95% block-bootstrap interval of 0.638 to 0.721. The realized S2 draw has RMS 0.6769.

## Average of five networks minus rule, bps

First interval: paths. Second: training runs. "Unresolved" unless both exclude zero.

**Agent-last (primary), J_0.25**

| Rule | S0: 0.5 | S1: constant 0.678 | S2: daily mixture |
|---|---|---|---|
| Published lookahead | -13.0 [-13.6, -12.4] [-17.6, -8.3] **DQN** | -7.1 [-7.9, -6.3] [-16.3, +2.1] | -5.8 [-6.9, -4.5] [-16.4, +4.9] |
| Inventory-aware (Task 003) | -2.8 [-3.2, -2.4] [-7.5, +1.8] | +3.3 [+2.7, +4.0] [-5.9, +12.5] | +5.1 [+4.0, +6.2] [-5.5, +15.7] |

**Against the inventory-aware rule, all orderings**

| | S0 | S1 | S2 |
|---|---:|---:|---:|
| Mean, agent-last | **-8.2 DQN** | **-5.9 DQN** | **-5.9 DQN** |
| Mean, agent-first | -0.9 | -0.0 | +0.0 |
| Mean, randomized | **+3.0 rule** | **+4.5 rule** | **+4.9 rule** |
| CVaR95, agent-last | +13.5 | +30.9 | **+38.2 rule** |
| CVaR95, agent-first | +22.6 | **+31.1 rule** | **+30.4 rule** |
| CVaR95, randomized | **+24.5 rule** | **+37.6 rule** | **+41.5 rule** |
| J_0.25, agent-first | +5.0 | +7.7 | **+7.6 rule** |
| J_0.25, randomized | **+8.4 rule** | **+12.8 rule** | **+14.0 rule** |

Bold: both intervals exclude zero. S0 reproduces Task 003 on new paths.

## Scale (S1 - S0)

- Change in the J_0.25 gap to the inventory-aware rule: +6.1 [+5.7, +6.6] paths, [+1.2, +11.0] runs, agent-last; +2.8 agent-first; +4.4 randomized. All established on both intervals.
- CVaR95 rises for every policy, as expected. Agent-last: network average +25.2, published +7.9, retuned +8.1, inventory-aware +7.7, TWAP +8.1.
- Mean cost **falls** slightly for every policy (agent-last: networks -1.3, inventory-aware rule -3.7, TWAP -1.5). The rules gain more than the networks.
- Networks become less alike. CVaR95 across the five agent-last networks spans 30 bps in S0, 61 in S1 and 70 in S2.

## Heterogeneity (S2 - S1)

- Small for the rules (J_0.25 changes by at most 0.8 bps). For the network average +2.1 agent-last, +1.3 randomized, -0.3 agent-first.
- The change in the gap to the inventory-aware rule is +1.8 [+0.8, +2.8] paths, [+0.4, +3.2] runs, agent-last. Agent-first there is none.
- Pooled CVaR95 is above the average within volatility deciles, because bad episodes concentrate in volatile days: agent-last, 190.7 against 179.5 for the network average and 152.6 against 150.1 for the inventory-aware rule. Between a fifth and a third of the worst 5% fall in the top volatility decile.
- In that decile (average sigma 1.21) the agent-last CVaR95 is 278 for the network average and 173 for the inventory-aware rule. The networks were trained at 0.5; in S2, 6.7% of steps have a volatility input above the 99.9% point of S0. Extrapolation is a plausible reason. It was not tested.

## Ranking by J_0.25

| | S0 | S1 | S2 |
|---|---|---|---|
| Agent-last | networks, inventory-aware, retuned, published, TWAP | inventory-aware, networks, retuned, published, TWAP | inventory-aware, networks, retuned, published, TWAP |
| Agent-first | inventory-aware, networks, retuned, published, TWAP | inventory-aware, networks, retuned, published, TWAP | inventory-aware, networks, retuned, published, TWAP |
| Randomized | inventory-aware, retuned, networks, published, TWAP | inventory-aware, retuned, published, networks, TWAP | inventory-aware, retuned, published, networks, TWAP |

## Uncertainty, by source

| J_0.25, average network minus inventory-aware rule, agent-last, S2 (+5.1) | 95% interval |
|---|---|
| Simulated paths | [+4.0, +6.2] |
| Five training runs | [-5.5, +15.7] |
| Which volatility days are drawn | [+3.2, +7.2] |

- Training runs dominate. At the ends of the sigma_RMS interval the S1 estimate is +1.9 and +5.2.
- The three are not combined, and training-path randomness is still not measured.

## Limits

- One constant volatility per 50-minute episode. No jumps, clustering or return replay. Pools, flow, arbitrage and fees remain simulated.
- The rules were tuned on forced completion and J_0.25; the networks were trained for the mean at 0.5. The comparison favors the rules.
- The best form found in Task 005A was not included, because its evaluation was separate. It would be a stronger benchmark.

## Checks

`research/task005a/verify.py b`: 744 numbers rebuilt from raw step records, 0 differ. Network rollouts and Rust replay agree to 1e-9 bps. Tests confirm that scenarios share shocks, that sigma = 0.5 reproduces the baseline, and that the first observation does not depend on sigma.
