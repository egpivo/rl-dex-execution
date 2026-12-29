# Research opportunities

Nothing here is authorized. Compute assumes 10-17 minutes per DQN training on one CPU thread and about 4 ms per evaluation episode (measured in the probe).

## Priority

| # | Work | Answers | New training | Compute |
|---|---|---|---|---|
| 1 | Report tail risk, training seeds and the TWAP definition in the manuscript | Risk is undisclosed | No | None |
| 2 | A1: exact cost decomposition for agent-last | Where the headline edge comes from | No | Minutes |
| 3 | A2: branch-based action values | Why the policy waits | No | Minutes |
| 4 | Fairer benchmarks: equal-slice schedule, CEX route | Is the edge against a real alternative? | No | Minutes |
| 5 | B1: five or more training seeds for agent-last | Is the headline one lucky run? | Yes | 1.5 h serial, about 20 min parallel |
| 6 | B2: risk-sensitive objective | Can the tail be fixed? | Yes | 3-6 h serial for a small grid with seeds |
| 7 | C: historical path replay (#90) | Does it hold on real prices? | No | Under its own contract |

Do 5 before 6: without a seed distribution, no model improvement can be told from noise.

## Track A: economic interpretation

| Hypothesis | Test | Evidence against it |
|---|---|---|
| **Stale quotes.** The edge comes from buying while a pool is below the oracle | Split the edge into quote gap, own impact, fee, gas, drift. Compare across arbitrage speeds | Edge sits mainly in own impact or gas |
| **Fee timing.** The policy waits for low fees, beyond waiting for cheap quotes | Compare action values with only the fee changed | No change in action or value at a fixed quote gap |
| **Sizing.** Smaller clips when effective depth is low | Branch over clip size under different pool depths | Clip size does not respond |
| **Waiting has option value** | Branch value of waiting against the best trade, by time left | Waiting adds no value outside dislocations |
| **Routing** matters little | Regret against the better pool at the same size | Large routing regret |
| **Regimes** | Repeat by volatility and flow level | Edge confined to one regime |

Two cautions. In this fee rule a low buy fee and a cheap quote move together, so changing one alone creates states the policy never saw; label those off-distribution. And "adverse selection" does not apply directly: noise flow is uninformed and the oracle is a martingale, so the agent faces price risk, not better-informed traders.

## Track B: model improvement

| Proposal | Weakness | Fair baseline | Training | Can fail because |
|---|---|---|---|---|
| **B1 Training seeds** | One checkpoint per headline cell | Same code, seeds and path blocks varied | 5-10 runs | Edge may shrink or vary |
| **B2 Risk-sensitive objective** (mean plus CVaR, or a distributional value) | Tail no better, or worse, than benchmarks | Lookahead and "TWAP" re-tuned on the **same** risk objective | About 20 runs | Average edge may disappear |
| **B3 Train under the evaluation rule** (forced completion) | Trained and judged on different endings | Current DQN, matched seeds | 5 runs | Small gain; an earlier higher-penalty variant was worse |
| **B4 Smaller or fixed-size clips** | Even schedules are impossible; "TWAP" is front-loaded | All policies get the same new actions | 5+ runs | Benchmarks may gain more than the DQN |
| **B5 Double DQN** | Q optimistic at the start state by about 15-25 bps | Current DQN, matched seeds | 5 runs | Better Q, same policy |
| **B6 State**: add reserves, one-hot previous action | Depth only indirect | Current state, matched seeds | 5+ runs | Existing features may suffice |

Not recommended: transformers, recurrent networks or PPO/SAC. The state is small, the horizon is 50 steps, and no evidence points to network capacity as the limit.

## Track C: historical path replay

Defined in research-kb #90, with nine open decisions. Untouched. Two facts from this audit matter to it: the network assumes a start price of 1,000 (`docs/architecture.md`), and tail risk should be an outcome, not only the mean.
