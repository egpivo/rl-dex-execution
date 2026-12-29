# Manuscript plan (proposal, not applied)

## Main line

An execution rule that prices what is left to buy by its cheapest completion cost: one coefficient, scales with order size over depth, no training. Learning adds 3.5 bps in one setting. The diagnosis came from studying the networks and the first rules, and the paper says so.

## Proposition 2 (draft)

Let a purchase of q cost `alpha q + beta q^2` with beta > 0. The least cost of buying R in l purchases is `V_l(R) = alpha R + beta R^2 / l`, reached only by equal parts.

*Proof.* The linear part sums to alpha R whatever the split. By Cauchy-Schwarz the sum of q_j^2 is at least R^2 / l, with equality only if all q_j = R / l.

*Remark (omitted linear term).* A rule that minimizes `alpha q + beta q^2 + chi (R - q)^2 / l`, and so leaves out `alpha (R - q)`, buys at an even pace over H periods at the first step only if `chi = beta + alpha H / 2` in bps of notional. The same equality holds at every later step along that path. Tuning chi therefore absorbs the missing linear cost.

*Proof.* The first-order condition is `alpha + 2 beta q = 2 chi (R - q) / l`. On the even path q = 1/H and (R - q)/l = 1/H at every step.

State with it: it ignores fixed gas, changing fees, arbitrage, discrete sizes and price risk; it gives a form, not the simulator's optimum. alpha turned out to depend on order size, which was not predicted.

## Structure (target 18 to 22 pages of main text)

| Section | Content | From |
|---|---|---|
| 1 Introduction | Question, findings, contribution | 1 |
| 2 Market and execution problem | Simulator, decision problem, fees | 2.1-2.2, 3.1-3.2 |
| 3 Execution policies | Lookahead, quadratic urgency, DQN | 2.3-2.4, 3.4, 3.9 |
| 4 Price risk and continuation cost | Propositions 1 and 2 | 3.8, new |
| 5 Experimental design | Seed blocks, tuning, criteria, order in which rules were developed | 2.5-2.6, 3.3 |
| 6 Results | Cost and tail; networks against the rule; volatility; order size | 3.5-3.10, Task 007 |
| 7 Discussion and conclusion | Use, limits | 4 |
| Appendix | Ladder, inventory-aware rule, four forms, orderings, fee modes, all runs, provenance | rest |

Section 5 keeps one paragraph on sequence: the form was chosen after the first network results, and each evaluation used new paths.

## Title

Recommended: **Execution under Dynamic AMM Fees: Learning, Inventory Costs, and Tail Risk**. It names the rule's subject and the learner. "How Much Does Reinforcement Learning Add to DEX Execution?" puts the answer "little, in one setting" at the front, which pulls the paper back toward a debunking piece.

## Corrections the draft needs in any case

- TWAP tail claim at volatility 0.68, randomized ordering (REPORT.md).
- "resembles a continuation cost" becomes Proposition 2, with the explanation for the size of the coefficient.
