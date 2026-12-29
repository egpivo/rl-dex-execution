# Proposed manuscript additions (not applied)

**Status:** superseded by the fifth manuscript round (2026-12-29), which also uses Task 006.


Aim: about half a page of net text. Two paragraphs, one small table; the figure and full tables can go to the appendix or the repository.

## Already applied to the draft, as instructed

- Proposition 1 motivates the inventory term and does not determine it (abstract, Section 3.9).
- CVaR95 spans reconciled: 53/41/30 bps on the Section 3.8 paths, 54/42/32 on the Section 3.9 paths; the abstract now says 30 to 54 over two sets.
- The two-interval reading is a decision rule, not a joint 95% confidence interval.
- "The term works mainly through pacing" softened to a statement about the size of the coefficient.

## Proposal 1. Replace the paragraph "What the added term does", second half (Section 3.9)

> The gain does not depend on this particular form. On $10{,}000$ further paths we crossed two inventory forms (linear, quadratic) with two time profiles ($1/\ell$, $w(\ell)$), each added to the original score and tuned, together with $\kappa$, for $J_{0.25}$ over the same number of candidates. Agent-last, a quadratic charge with $1/\ell$ lowers $J_{0.25}$ by $9.0\bps$ relative to the linear original, a linear charge with $w$ by $7.8$, and the quadratic charge with $w$ by $7.3$. The other orderings show the same pattern. The best rule in every ordering is quadratic with $1/\ell$ and no linear urgency term, a one-parameter rule that is $1.2$ to $2.8\bps$ better than Eq. (eq:riskterm). The improved rules keep buying in the second half of the horizon, where the retuned original has already finished. This is consistent with a pacing effect but does not identify it.

## Proposal 2. New paragraph in Robustness (Section 3.10)

> **Volatility.** The simulator uses an annualized volatility of $0.5$. The root mean square of $885$ daily ETH/USDC volatilities on Bybit (2024-01 to 2026-08) is $0.68$. We reran the frozen policies at that value and with one observed daily volatility drawn per episode, without retuning. Agent-last, the average retrained network keeps its mean advantage over the inventory-aware rule ($8.2$, $5.9$, and $5.9\bps$), but its CVaR$_{95}$ rises by $25\bps$ against $8\bps$ for the rule, and its $J_{0.25}$ advantage over the published lookahead is no longer established. Variation between days adds little to the means but widens the tail gap to the inventory-aware rule by a further $7\bps$. Agent-first there is no mean difference from that rule, and under randomized ordering the rule is better in every scenario. The daily volatilities have not been independently reviewed. This tests transfer, not policies re-optimized for the higher volatility.

## Proposal 3. Abstract, one sentence

> At the root-mean-square daily volatility of a major exchange, the agent-last mean advantage over the inventory-aware rule falls from $8.2$ to $5.9\bps$, and the advantage over the published lookahead on the risk-weighted criterion is no longer established.

## Proposal 4. Optional figure

`research/task005a/results/inventory_by_form.png`: share of the order left, by form. It shows the pacing result at a glance.

## Proposal 5. A real price-responsive fee (limitations or fee-rule section)

Text at the end of [onchain-fee/REPORT.md](onchain-fee/REPORT.md).

## Open point for the author

If Proposal 1 is accepted, the paper's main benchmark is a rule it reports as second best. Either say so plainly, or compare the networks with the best rule on matched paths first (step 1 of the memo). The second is stronger.
