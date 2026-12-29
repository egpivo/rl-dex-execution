# Task 005A: why the inventory term helps

**Answer: pacing, not the quadratic inventory risk of Proposition 1.** Changing the inventory form alone (linear to quadratic) or the time profile alone (1/l to w) gives nearly the whole gain. Doing both adds nothing and is slightly worse than the better single change. The Task 003 rule is not the best form. The best form in every ordering is **quadratic with the 1/l profile, with the published urgency term switched off (kappa = 0)**.

Design and rules: [PROTOCOL.md](PROTOCOL.md). Validation seeds 540,000-549,999, evaluation 550,000-559,999, 11,784 candidates, none failed. Selection committed at `df82b16` before the single evaluation.

## Results, rules tuned for J_0.25 (bps)

| | LI (published form, retuned) | LW | QI | QW (Task 003 form) |
|---|---:|---:|---:|---:|
| **Agent-last** mean | 115.2 | 106.8 | **104.7** | 107.6 |
| CVaR95 | 150.5 | **144.3** | 146.2 | 144.3 |
| **J_0.25** | 124.0 | 116.2 | **115.1** | 116.8 |
| Agent-first J_0.25 | 111.2 | 98.9 | **98.3** | 101.1 |
| Randomized J_0.25 | 113.5 | 104.8 | **104.1** | 105.2 |

Differences in J_0.25, 95% paired path intervals:

| | Agent-last | Agent-first | Randomized |
|---|---|---|---|
| Quadratic - linear, at 1/l (QI - LI) | -9.0 [-9.3, -8.6] | -12.9 [-13.2, -12.7] | -9.4 [-9.7, -9.1] |
| Profile w - 1/l, linear (LW - LI) | -7.8 [-8.2, -7.5] | -12.3 [-12.6, -12.0] | -8.7 [-9.0, -8.4] |
| Quadratic - linear, at w (QW - LW) | +0.6 [+0.3, +0.8] | +2.2 [+1.9, +2.4] | +0.5 [+0.2, +0.7] |
| Task 003 form - best form (QW - QI) | +1.7 [+1.5, +1.9] | +2.8 [+2.6, +3.0] | +1.2 [+0.9, +1.4] |
| Interaction | +9.5 [+9.1, +9.9] | +15.1 [+14.8, +15.4] | +9.9 [+9.5, +10.2] |

- The interaction is as large as either main effect: the two changes are **substitutes**.
- Tuning for the mean gives the same picture on the mean: QI best in all orderings, LI worst.
- QI does not dominate. Under randomized and agent-last ordering LW and QW have 2 to 3 bps better CVaR95.
- The Task 003 rule replicates: retuning the same form on new paths moves J_0.25 by at most 0.2 bps.

## What the better rules do differently (agent-last, descriptive)

| | LI | LW | QI | QW |
|---|---:|---:|---:|---:|
| Share left after 10 / 25 / 40 steps | .56 / .01 / .00 | .50 / .28 / .18 | .61 / .36 / .14 | .45 / .33 / .22 |
| Mean squared unbought inventory | **0.136** | 0.167 | 0.199 | 0.154 |
| Execution price before fees | 70.9 | 66.1 | 63.4 | 66.0 |
| Pool fees | 34.2 | 31.9 | 31.9 | 32.5 |
| Gas | 9.9 | 8.7 | 9.3 | 9.0 |
| Average quote less quote paid | 0.9 | 19.9 | 22.3 | 18.0 |
| Bought in last five steps | 0.1% | 12.0% | 7.4% | 9.1% |
| Forced purchase, share of order | 0.01% | 0.91% | 0.92% | 0.42% |

1. **Lower inventory exposure: no.** Every improved rule carries *more* unbought inventory than LI agent-last, and slightly more under randomized ordering. Agent-first, LW and QI carry a little less (0.18 against 0.20). On the coarse validation grid the alternatives are cheaper than LI at equal exposure in every band and ordering (exploratory), so exposure does not explain the gain.
2. **Pacing: consistent with the evidence.** LI has bought 99% of the order by step 25. The others keep buying in the second half. A linear charge has a marginal value that does not fall as inventory falls, and 1/l raises it over time, so LI finishes early. Either change lets urgency relax as the order fills.
3. **Lower pre-fee cost: yes, the largest component** (-4.8 to -7.5 bps). Fees fall by 1.7 to 2.3 and gas by up to 1.2.
4. **Deadline concentration: it rises, not falls.** Forced purchases stay below 1% of the order.
5. **Dynamic fees.** The fee rate paid falls from 33.9 to about 32 bps. The improved rules buy when the best quote is 18 to 22 bps below its episode average; LI shows almost no such gain. Quotes respond to the policy's own trades, so this is not a clean timing effect.

These are accounting facts and associations. None identifies a cause.

## A reading of the winning form (interpretation, not a result)

With kappa = 0, QI scores an action by its cost now plus a term proportional to R'^2/l. That is the shape of the remaining cost when price impact is linear in trade size and the rest is bought evenly: l trades of R'/l cost l (R'/l)^2 = R'^2/l. It looks more like a **continuation cost** than a price of risk. The tuned coefficient is several times what a single pool's reserves imply, and the grid boundary kappa = 0 is natural (a negative urgency was not tried). Whether a proper multi-step value function would do better is open.

## Limits

- Forms were compared inside one simulator with one order size and horizon.
- Many comparisons, no multiplicity correction. The main effects are far beyond any such correction; differences near 0.5 bps are not meaningful.
- No network was run on these paths. The Task 003 comparison used QW, which is 1.2 to 2.8 bps worse on J_0.25 than QI. A comparison of the networks with QI would need its own matched evaluation; subtracting numbers across blocks is only indicative.
- One extension of the tuning grid was needed and was applied equally to all forms (see protocol).

## Checks

- 26 library tests pass, including: QW reproduces the Task 003 rule action by action; LI equals the published rule at a larger kappa; eta = 0 nests the published rule; the forms differ from each other.
- `verify.py a` rebuilds costs from raw step records and reselects parameters from the raw tables: 264 numbers, 0 differ.
- Costs reconcile to 1e-9 bps; every order completes.
