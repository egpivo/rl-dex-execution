# Baseline audit: inference, accounting, counterfactuals, risk

2026-12-29. Two scripts produced every number: `probe.py` (520 episodes, development seeds 30,000-30,019) and `describe_committed.py` (statistics from the original CSVs, no simulation). No training. The final block was not re-run; its committed results were read. An independent language-model review checked the numbers on 2026-12-29 and its corrections are included; no human has reviewed this.

## Answers

| Question | Answer |
|---|---|
| Do all six checkpoints load? | Yes |
| Can we get actions for supplied states? | Yes, from any 16-value vector |
| Can we extract Q-values? | Yes, all eight per state. **Their level is not calibrated** (below) |
| Can we record without changing behaviour? | Yes. Recorded and original runs gave identical summaries in 120 of 120 episodes |
| Can the same state be evaluated under other actions? | Yes, by replaying the actions up to that point. 96 of 96 branches reached the identical state and kept the same oracle path |
| Can lookahead be evaluated on the same states? | Yes. A Python port matches the committed Rust results in 60 of 60 episodes |
| Does any of this need retraining? | No |

## Q-values

| Checkpoint | Cost implied by Q at the start | Realized, forced ending | Realized, training ending |
|---|---:|---:|---:|
| dynamic, agent-first | 69.6 | 86.5 | 87.6 |
| dynamic, random | 81.9 | 94.5 | 96.1 |
| dynamic, agent-last | 75.6 | 97.7 | 98.6 |
| constant fee | 88.4 | 116.0 | 114.2 |
| monopoly | 70.5 | 90.9 | 94.1 |
| completion-aware | 68.6 | 89.0 | 89.3 |

bps. Realized costs are 20-seed means, with a standard error of about 7-10 bps. Every episode starts in the same state, so Q is one number per checkpoint. At that state Q is optimistic for all six checkpoints. Against the 1,000-seed final means the gap is about 15 to 25 bps for the three dynamic-duopoly checkpoints. The change of ending rule does not explain it: the gap is similar or larger under the training ending. Other states were not tested. Use Q to rank actions with caution, and use simulated branches to measure value.

## Accounting

This identity holds by construction in the simulator (confirmed in the probe):

`shortfall = drift + slippage excluding fee + fee + gas + terminal penalty`

| Requested cost | Available? |
|---|---|
| Trading fee, gas | Yes, exact |
| Timing | Yes: "drift", the oracle move from arrival to trade |
| Price impact | Agent-first: yes. Slippage splits exactly into **quote gap** (pool mid against oracle) and **own impact**. Agent-last and random: no, up to 29 bps wrong from recorded state. It needs the pool state at execution, a small bridge change |
| Terminal penalty | Yes; zero under forced completion |
| Forced final leg | Reported, but **already inside** the other terms. Adding it double-counts |
| Routing | Not an additive part. It is a comparison with the best alternative route, so it needs a counterfactual |

## Risk: the paper reports means only

Final block, 1,000 seeds, bps, higher is worse. **Post hoc.** CVaR95 is the mean of the worst 5% of episodes.

| Order | Policy | Mean | SD | P95 | CVaR95 |
|---|---|---:|---:|---:|---:|
| Agent-first | DQN | 85.7 | 26.2 | 127.7 | 139.8 |
| | Lookahead | 100.6 | 27.6 | 142.6 | 155.8 |
| | "TWAP" | 111.2 | 12.9 | 132.7 | 139.3 |
| Random | DQN | 96.6 | 38.2 | 163.1 | **200.9** |
| | Lookahead | 102.2 | 26.1 | 143.5 | 155.8 |
| | "TWAP" | 112.9 | 13.7 | 135.6 | 142.2 |
| **Agent-last (headline)** | DQN | 100.3 | 29.2 | 148.4 | 167.7 |
| | Lookahead | 113.6 | 25.3 | 154.7 | 166.0 |
| | "TWAP" | 123.1 | 13.9 | 145.2 | 152.9 |

CVaR95 difference, DQN minus benchmark, with 95% bootstrap interval:

| Order | Against lookahead | Against "TWAP" |
|---|---:|---:|
| Agent-first | -16.0 [-20.3, -11.6] | +0.4 [-2.9, 3.7] |
| Random | **+45.2** [33.2, 56.1] | **+58.7** [46.7, 69.9] |
| Agent-last | +1.7 [-4.4, 7.2] | **+14.8** [9.6, 19.3] |

- In the headline setting the DQN lowers the average cost but not the tail. Against "TWAP" its tail is worse.
- Under random ordering the tail is much worse. In the DQN's worst 5% of episodes the forced final leg averages 98 bps, against 9 bps overall. That points to leaving too much to the end.
- The DQN's spread is about twice that of "TWAP" in every ordering. It loses to lookahead on 16% of seeds agent-last and 30% under random ordering; the worst seeds are 51 and 139 bps worse.
- The policy was trained on the mean, so this is a trade-off it was never asked to avoid.

## Training seeds

Five replicates, agent-first, 300 development seeds: edges of -11.0, -10.9, -13.2, -13.0 and -13.0 bps, mean -12.2, 95% t-interval about -13.7 to -10.8. The sign is stable. **The published agent-first checkpoint scores -15.5 on the same 300 seeds, better than all five replicates**, so its edge is probably somewhat flattering. The headline may carry the same bias, and that cannot be checked today. The interval is for the average over training seeds, not for one retrained model. Other limits: only the framework seed varies (same training paths and validation seeds), the evaluation seeds were visible during development, and **there is no replicate for the agent-last headline**.

## What the policy appears to do

Existing action logs (agent-first): the DQN waits in 68% of steps. It trades in 59% of steps when the best pool is over 20 bps cheap relative to the oracle (only 282 of 15,000 steps), and in 17% when it is over 20 bps dear (7,440 steps).

A plausible reading is that part of the edge comes from **buying from pools whose price lags the oracle**, before arbitrage corrects them. That gain would come at the liquidity providers' expense. It fits the agent-first result, but the edge persists agent-last, so this cannot be the whole story. Not tested.

## Benchmark weaknesses

- **"TWAP" is penalized by gas.** On development seeds it pays 20.8 bps of gas, against 7.3 for the DQN and 9.4 for lookahead, because it trades at every step. That is about half of the DQN's advantage over it. No benchmark follows an equal-slice schedule.
- **The CEX is excluded.** In the model the arbitrageur trades there for a 10 bps fee, while the agent pays 86-123 bps on the pools. A reader will ask why the order goes to the pools at all.

## Limits

20 development seeds are enough to check plumbing, not to estimate performance. The branch test covered 12 states and its outcomes are not evidence about policy quality.
