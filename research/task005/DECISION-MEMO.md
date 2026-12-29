# Task 005: scientific decision memo

> **Update, 2026-12-29:** step 1 below was run. The agent-last mean advantage over the best simple rule is 3.6 bps at volatility 0.5 and not established at 0.678; the rule is better on the mean in the other orderings. This changes the recommendation from A to D. See [Task 006](../task006/REPORT.md).

## What we now know

1. **The Task 003 rule's gain does not depend on its Proposition 1 form.** Adding a quadratic charge or the w profile captures almost the whole gain either way; together they add nothing. Better pacing is consistent with the evidence but not identified. A simpler rule with one parameter (quadratic remaining inventory over remaining time, no original urgency term) is better on J_0.25 in every ordering, by 1.2 to 2.8 bps. ([005A](../task005a/REPORT.md))
2. **Agent-last, the networks' mean advantage survives higher volatility, smaller against the inventory-aware rule (8.2 to 5.9 bps). Their tail does not hold up.** At the empirical volatility scale their tail grows about three times as much as the rules' agent-last. The agent-last advantage on J_0.25 is then unresolved against every lookahead rule tested. Against the published rule this reading is close to the threshold. ([005B](../task005b/REPORT.md))
3. **What is left of the case for learning** is a mean saving of 6 to 8 bps agent-last over the Task 003 rule. That rule is now known not to be the best simple one, and the networks have not been compared with the best one on matched paths.

4. **Real fees respond to price deviation, but on a much smaller scale.** Swap data already in the lake show one live pool with such a rule. Its fee is 3.5 to 4.6 bps in most weeks against a base of 30 in the simulator, and its response to deviation is less than a tenth of the simulated one. This limits any practical reading of the savings. ([on-chain fee note](onchain-fee/REPORT.md))

## Negative results

- Lower inventory exposure is not needed for the gain: at equal exposure the alternative forms have a lower mean (validation paths, exploratory).
- The Task 003 form lost to a simpler one.
- Volatility differing between days, at the same average variance, changes means and the rules little. It does widen the networks' tail gap agent-last (+7.2 bps) and randomized (+4.0).
- No volatility scenario makes the networks look better against the inventory-aware rule on J_0.25.

## Recommendation: A, in a small form

| Option | View |
|---|---|
| **A. Upgraded multi-step planner** | **Recommended next.** The winning form looks like a continuation cost, so the open question is whether the remaining agent-last advantage is learning or only better planning. This is the question a reviewer will ask |
| B. Historical oracle replay | Worth doing after A. It tests external validity, but its verdict depends on a benchmark that is still improving. 005B already answers the volatility-scale part |
| C. Risk-sensitive DQN training | Not yet. 005B shows a real weakness, but it could come from training at one volatility rather than from the objective. A simple rule already has a better tail |
| D. Stop model development | Acceptable if time is short. The paper then has to claim less: a mean advantage under one ordering, against one-step rules |

**Smallest useful A:**
1. Run the 18 frozen networks and the best 005A form, in both its J-tuned and mean-tuned versions, on one new matched block, S0 and S1. No tuning and no training; about 5 minutes on the same machine (005B took about 2 minutes per scenario).
2. If a mean advantage remains agent-last, build a planner that optimizes over several steps with a public forward model, tuned on validation paths only, and compare once.

Across blocks, which is only indicative, a mean gap of about 4 to 6 bps agent-last probably remains, so step 2 is likely to be needed. Either outcome is informative.

Every next step needs separate approval. Seeds 530,000-539,999 stay reserved for the checkpoint-selection design.
