# Task 005: scientific decision memo

## What we now know

1. **The Task 003 rule works because it paces the order, not because it prices quadratic inventory risk.** Changing the inventory form or the time profile alone captures almost the whole gain; together they add nothing. A simpler rule with one parameter (quadratic remaining inventory over remaining time, no original urgency term) is better on J_0.25 in every ordering, by 1.2 to 2.8 bps. ([005A](../task005a/REPORT.md))
2. **The networks' mean advantage agent-last survives higher volatility; their risk does not.** At the empirical volatility scale their tail grows about three times as much as the rules' agent-last. The agent-last advantage on J_0.25 is then unresolved against every lookahead rule tested. ([005B](../task005b/REPORT.md))
3. **What is left of the case for learning** is a mean saving of 6 to 8 bps agent-last over the Task 003 rule. That rule is now known not to be the best simple one, and the networks have not been compared with the best one on matched paths.

## Negative results

- Proposition 1 does not explain the rule's gain. Better rules carry more unbought inventory agent-last.
- The Task 003 form lost to a simpler one.
- Volatility differing between days, at the same average variance, changes little.
- No volatility scenario makes the networks look better against the inventory-aware rule on J_0.25.

## Recommendation: A, in a small form

| Option | View |
|---|---|
| **A. Upgraded multi-step planner** | **Recommended next.** The winning form looks like a continuation cost, so the open question is whether the remaining agent-last advantage is learning or only better planning. This is the question a reviewer will ask |
| B. Historical oracle replay | Worth doing after A. It tests external validity, but its verdict depends on a benchmark that is still improving. 005B already answers the volatility-scale part |
| C. Risk-sensitive DQN training | Not yet. 005B shows a real weakness, but it could come from training at one volatility rather than from the objective. A simple rule already has a better tail |
| D. Stop model development | Acceptable if time is short. The paper then has to claim less: a mean advantage under one ordering, against one-step rules |

**Smallest useful A:**
1. Run the 18 frozen networks and the best 005A form on one new matched block, S0 and S1. No tuning and no training; about 5 minutes of compute.
2. If a mean advantage remains agent-last, build a planner that optimizes over several steps with a public forward model, tuned on validation paths only, and compare once.

Step 1 alone may settle it. Either outcome is publishable.

Every next step needs separate approval. Seeds 530,000-539,999 stay reserved for the checkpoint-selection design.
