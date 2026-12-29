# Task 003 report

**Bottom line: against a retuned rule with one inventory term, the DQN's mean saving falls from 15.0 to 8.2 bps agent-last, from 11.3 to 1.0 agent-first, and reverses under randomized ordering. The primary comparison (agent-last, lambda = 0.25) is unresolved. Do not train a risk-sensitive DQN now.**

Protocol and code were committed before validation (`d55b68d`), the chosen parameters before evaluation (`9a283da`). One evaluation on 10,000 unused paths (520,000-529,999). No network was trained.

## Results

Average of the five retrained networks minus the inventory-aware rule tuned at lambda = 0.25. Negative favors the DQN. Brackets: 95% t interval over training runs.

| Ordering | Mean | J_0.25 (primary) | CVaR95 | Reading fixed in advance |
|---|---:|---:|---:|---|
| Agent-first | -1.0 [-3.1, +1.0] | +5.2 [-3.1, +13.4] | +23.8 [-3.8, +51.4] | Unresolved |
| Randomized | +3.1 [+0.8, +5.3] | +8.7 [+2.1, +15.4] | +25.7 [+3.8, +47.6] | Rule better |
| Agent-last | **-8.2 [-9.2, -7.3]** | -2.8 [-7.4, +1.9] | +13.6 [-2.6, +29.9] | Unresolved |

"Unresolved" is not equivalence.

- **Effect of the term itself**, against the original rule tuned on the same criterion and paths: mean -10.1 / -8.8 / -8.0 bps, CVaR95 -10.5 / -6.8 / -4.5 (agent-first / randomized / agent-last). Retuning kappa alone gives another 13 to 16 bps of CVaR95 against the published rule.
- **Total against the published lookahead**: mean -10.3 / -7.5 / -6.7, CVaR95 -24.0 / -20.4 / -20.9.
- **Mean only**: all five agent-last networks beat the rule, by 8.2 on average, or 6.4 against a rule tuned for the mean. Agent-first the 1.0 is not distinguishable from zero across runs; the original network, better than all five replicates, is 4.3 cheaper than the rule.
- **Agent-last source, against published lookahead**: price before fees -22.0, fees +9.1, gas -2.0, drift -0.1, total -15.0. The Task 002 split repeats on new paths.
- **CVaR95 of a randomly drawn network** (mixture) is 160.7 / 164.3 / 161.0, against an average network CVaR95 of 156.1 / 161.4 / 159.2.

## Theory

The proposed variance formula is right, including its indexing: inventory after step t's trades, price at step t. See `THEORY.md`. Path by path the identity holds to 0.0003 bps. The approximation is within 0.1% of the exact standard deviation. It covers drift only, not all shortfall variance and not CVaR.

## Is the new term just another kappa?

No. The best single kappa on a grid from 0 to 100 matches 76-78% of the selected rules' decisions and no complete path out of 300. But the term is not purely a price of risk either: a trader who cares only about the mean would still choose eta 120-200, and the selected 240 is about eight times the value implied by lambda = 0.25 (under normal costs, `0.25 x 2.063 x 2378 / (2 SD)`, about 30 at SD 20). It mostly fixes the pacing of purchases.

## Recommendation on a risk-sensitive DQN: not now

1. The bar has moved. Under randomized ordering the networks lose to a transparent rule on the mean, and agent-first no advantage is established, so a risk penalty would have to improve mean and tail together.
2. The published mean gain was partly a weak benchmark. More training does not address that.
3. The planners still use the old urgency term. Giving them the new one needs no training and is the next fair test.
4. If one learning experiment is wanted, make it agent-last only: repeat the five runs, save every state, select on J (`CHECKPOINT-SELECTION.md`). It tests whether the unstable tail is a selection problem before a new objective is added.

A risk-sensitive DQN would add value if, agent-last, it kept most of the 8.2 bps while matching the rule's tail.

## Limits

- The rule was tuned on J, with 10,000 paths, under forced completion. The networks were selected on mean cost, with 50 paths, under the standard rule. All three favor the rule.
- Lambda = 0.25 was chosen after Task 002. It is a scenario, not a calibrated preference.
- The five runs share their training paths. Variability from training paths is not measured.
- The rule's form was designed after seeing Task 002, on other paths.
- Three orderings, no multiplicity correction. Agent-last was named primary in advance.
- Everything is conditional on this simulator.

## Checks

`verify.py` shares no code with `analyze.py`: 180,000 network episodes match between the Python and Rust paths, shortfall and drift are rebuilt from cash flows and actions, all statistics match, and path intervals match a separate influence-function calculation within 0.03 bps. All 30 selections are the validation minimum. No candidate failed and none hit the grid's upper edge. Rust tests: 22 pass, five of them new.

An independent model review re-derived the proposition and recomputed both new tables and most of the prose from per-path data. It found no error in the derivation, tables or selection. It found one wrong number (ten times, now eight) and several places where the wording was stronger than the evidence; all were corrected. No human has reviewed this round.
