# Task 008: the quadratic-urgency rule across market settings

17 markets x 3 orderings, 10,000 new paths each (650,000-659,999), rules only. Protocol and tuned coefficients were committed before evaluation. All tables: `results/tables.txt`. Gains are competitor minus quadratic urgency in bps; positive favours quadratic urgency. One simulator; no human review.

**Superseded in part.** The TWAP here trades at every step. Task 009 compares the rule with tuned, sparser schedules; use that comparison.

## Findings

1. **The advantage over the linear lookahead does not need dynamic fees.** It is positive, with the 95% path interval above 0, in all 51 market-ordering cells on both criteria, with coefficients frozen at baseline and with both rules retuned.

| Both tuned for the same criterion | Range over 51 cells | Baseline (last / first / random) | Constant 30 bps |
|---|---|---|---|
| Frozen, mean | 4.6 to 26.4 | 11.1 / 14.4 / 10.4 | 10.6 / 10.2 / 10.1 |
| Frozen, J_0.25 | 5.6 to 21.4 | 8.8 / 12.6 / 9.2 | 5.6 / 11.2 / 6.3 |
| Retuned, mean | 6.9 to 20.0 | 11.4 / 15.1 / 10.5 | 7.7 / 10.1 / 8.1 |
| Retuned, J_0.25 | 4.0 to 19.2 | 9.8 / 13.1 / 9.7 | 6.1 / 8.6 / 6.6 |

Dynamic fees add to it: after retuning, the gain is 2.4 to 4.9 bps larger at baseline than at constant 30 bps.

2. **The advantage over TWAP is also positive in all 51 cells on the mean and J_0.25, but about half of it depends on dynamic fees.** Mean, frozen: 20.7 / 25.7 / 21.1 at baseline, 10.4 / 14.4 / 13.0 at constant 30 bps. The weakest cell is constant 100 bps, agent-last: 1.5 on the mean and 0.7 on J_0.25 (retuned: 10.7 and 9.6).

3. **With constant fees, what remains against TWAP is mostly gas.** TWAP trades at every step and pays 20.8 bps of gas. Excluding gas from each policy's cost, the mean-tuned frozen rule differs from TWAP by -2.7 / +2.7 / +1.4 at constant 30 bps, against +8.0 / +13.8 / +9.3 at baseline. With agent gas set to zero under dynamic fees, the gain is 8.8 / 14.0 / 9.6. This is accounting, not a causal split; zero gas with constant fees was not simulated.

4. **The tail does not carry over without retuning.** With the frozen J_0.25 rule, CVaR95 is worse than TWAP's by 4 to 12 bps at constant 30 bps and 24 to 29 at constant 100 bps, by 3 with the fee coefficients halved (randomized only), and by 1 to 5 at zero gas. Retuning restores it everywhere except zero gas, where TWAP keeps the better tail (1.5 to 5.8 bps). Against the linear lookahead, the frozen tail gain is positive in 49 cells and unresolved in two (constant 30 bps, agent-last and randomized); after retuning it is reversed at constant 100 bps, agent-first and agent-last (1.9 and 5.3 bps).

5. **Which settings matter.** The own-imbalance and rival coefficients do not matter at x0.5 or x2 (changes of 0.1 bp). The oracle coefficient does: doubling it raises the mean gain over TWAP to 29 to 35, halving it lowers it to 16 to 21. Gas of 10 X raises the gain over TWAP to 75 to 80 almost mechanically. Slow arbitrage (0.2) raises it to 45 to 71.

6. **When the frozen coefficient is good enough.** Mean regret against retuning is at most 1.5 bps in 44 of 51 cells. It fails at constant 100 bps (2.2 to 9.2) and arbitrage speed 0.2 (5.2 to 25.6; agent-last worst), and is 2.5 at speed 0.5, agent-last.

7. **One reversal against the published lookahead** (kappa 16): arbitrage speed 0.2, agent-last, mean, frozen: 2.1 bps worse. It is the regret in item 6; the retuned rule is ahead.

## A check on the theory

The relation chi = beta + alpha H / 2 says that a higher fee needs a larger chi. Retuned chi for the mean rises with the constant fee in every ordering: 960 / 1870 / 4851 at 5 / 30 / 100 bps agent-last, 1700 / 3012 / 7102 agent-first, 1056 / 2738 / 7102 randomized. The direction is as implied. The slope is not: about 41 to 64 per bp of fee, against 25. This check was not in the protocol.

## What it means for the paper

- The rule can be presented as a one-parameter improvement on lookahead that holds with and without dynamic fees.
- The comparison with TWAP should state the gas share and that it is about twice as large under dynamic fees.
- The claim that the rule has a better tail than TWAP belongs to the baseline market, or to a rule retuned for the market.
- Practical guidance: retune when the fee level or arbitrage speed changes a lot; not for order size (Task 007), gas, or the fee coefficients.

## Limits

One group moves at a time. The networks were not run, so nothing here says what learning would add in these markets. TWAP trades at every step; a TWAP with fewer slices would pay less gas and is the natural next comparator. No multiplicity correction.

## Checks

Cost components add to shortfall within 2e-9 bps on 5.1 million episodes; every order completes; a separate program using influence functions instead of the bootstrap compared 6,804 numbers and none differed. Constant 30 bps equals the dynamic rule with zero coefficients in a unit test. One tuning grid was extended before evaluation (see the protocol). Raw data (17 episode files): deepfrk `~/rl-dex-task008/r`, hashes in `results/data.sha256`; not yet in the cold archive.
