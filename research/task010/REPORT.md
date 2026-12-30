# Task 010 report: networks that can split small purchases

30 networks trained on 2026-12-30 on an Apple M1 Ultra in 22.5 minutes; no failures, restarts or exclusions. Protocol: `PROTOCOL.md`. Checkpoints and coefficients were committed (`74ef27f`) before the evaluation on 670,000-679,999. Not reviewed by a human.

## Main result

Mean cost in bps, average of five networks; lower is better.

| Policy | Agent-first | Randomized | Agent-last |
|---|---:|---:|---:|
| Networks, original 8 actions | 89.4 | 98.3 | 99.1 |
| Networks, 10 actions (two small splits added) | 87.9 | 87.9 | 85.2 |
| Networks, 15 sizes with automatic routing | 88.7 | 93.5 | 91.0 |
| Quadratic urgency on the same 10 actions | 83.4 | 84.4 | 85.2 |
| Quadratic urgency, free sizes | 80.6 | 83.2 | 87.2 |
| Equal slices | 86.5 | 86.6 | 84.2 |

## Primary comparisons (agent-last, mean, original checkpoint selection)

| Sizes networks minus | Difference | Path interval | Run interval | Reading |
|---|---:|---|---|---|
| original networks | -8.1 | [-8.5, -7.8] | [-10.8, -5.5] | better |
| free-size quadratic urgency | +3.8 | [+3.4, +4.2] | [+1.1, +6.6] | worse |
| equal slices | +6.8 | [+6.4, +7.2] | [+4.1, +9.5] | worse |

This is the protocol's second outcome: for this learner and training budget, a one-coefficient rule or a schedule does as well or better.

## Secondary

1. **Two extra actions are enough to remove most of the networks' handicap.** The 10-action networks beat the original ones by 13.9 bps agent-last (run interval 10.6 to 17.3) and 10.4 randomized (7.0 to 13.8); agent-first the gain of 1.5 is unresolved.
2. **They do not beat the simple rules.** Against free-size quadratic urgency they are worse agent-first (+7.3) and randomized (+4.7); agent-last -1.9 is unresolved (run interval -5.3 to +1.5). Against equal slices all three differences (+1.0 to +1.4) are unresolved. On the same 10 actions the rule is better agent-first (4.5) and randomized (3.6), and agent-last the difference is 0.0, unresolved (run interval -3.4 to +3.4). Unresolved is not equivalence.
3. **The networks' 3.5 bps advantage over the rule in the original action set, agent-last, is reproduced here (-3.5) but does not appear in either wider set.**
4. **Fifteen sizes did worse than ten actions** on the mean in the randomized (+5.6) and agent-last (+5.8) orderings. The two sets differ in more than their number of actions (shares of the order against shares of what is left; routing given against chosen), so the cause is not identified. It is not evidence against finer sizes: the rules gain from them.
5. **Tails stay worse.** CVaR95 is 25 to 28 bps above the mean-tuned free-size rule's for the 10-action networks, and 30 to 73 above for the 15-size networks. Single agent-last 15-size runs range from 143 to 251.
6. **Selecting on 2,000 paths instead of 50** lowers the mean by at most 1.4 bps and changes no mean reading against the free-size rule or equal slices. Agent-last it lowers the 15-size networks' CVaR95 from 199 to 144 in the average, but five runs do not resolve that (run interval -113 to +3).

## Learning curves

`results/curves.txt` gives the average cost of the saved networks on the 2,000 scoring paths. Per-run validation curves are in `results/checkpoints.json`.

## Checks

6,795 estimates and intervals recomputed by separate code, 0 differ. Replayed network actions reproduce the simulator's shortfall within 1e-9 bps; components add up; all orders complete. No rule coefficient was at the edge of its grid.

## Limits

One learner, one architecture and 12,000 episodes, with settings chosen for the original action set. Training paths are common to all runs. One market, order size and volatility. Many secondary comparisons without a multiplicity correction. The result says what this DQN adds, not what learning could add.

## Addendum: paired intervals (no new runs)

`paired.py` recomputes the network-against-network comparisons with intervals paired by training seed, beside the Welch intervals named in the protocol (`results/paired.json`). Added after the results were seen. The manuscript requires both, and the path interval, to exclude zero. One reading changes: ten actions against eight, agent-first, checkpoints chosen on 2,000 paths, mean -2.4 bps (Welch [-4.2, -0.5], paired [-4.9, +0.2]) is unresolved. Two selections of the same runs are compared with the paired interval only. `paper9.py` writes the reorganized main-text tables.
