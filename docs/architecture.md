# Original system

Source: `amm-lab@f37ee93`. Everything here was read from code unless marked.

## Components

A Rust simulator (`src/sim/`) runs as a subprocess (`rl_equilibrium_bridge`) and exchanges JSON lines with Python (`gym_env.py`). The DQN is a PyTorch network in `dqn_core.py`. No market data is read at runtime.

## One step

One step is one minute. The horizon is 50 steps and the order is to buy 50 Y (about 50,000 X).

1. The policy observes the state and chooses an action.
2. Agent, noise flow and arbitrage trade. The agent goes first (`before`), last (`after`), or by a coin flip (`random`).
3. The oracle price advances (GBM, zero drift, 50% annual volatility).
4. Fees are recomputed from the new state and apply to the next step.

**Timing:** the policy sees no future information. Under `after`, the action is chosen on the state *before* noise and arbitrage but executes *after* them. The observed quote is then stale, and the fee is not (fees are fixed within a step).

## State

The network receives 16 values. The raw observation (22 fields) is also returned at every step.

| # | Feature | Scaling |
|---|---|---|
| 0, 1 | Remaining inventory, remaining time | fraction |
| 2 | Oracle price | (ln S - ln 1000) x 10 |
| 3, 4 | Pool A and B mid minus oracle | bps / 100 |
| 5 | Pool A mid minus pool B mid | bps / 100 |
| 6-9 | A buy, A sell, B buy, B sell fee | fraction x 100 |
| 10 | Realized volatility, 20 steps | annualized |
| 11-13 | Cost premium of buying 10, 25, 50% of remaining on the best pool | bps / 100 |
| 14 | Gas / oracle price | |
| 15 | Previous action / 8 | |

- Pool reserves are in the raw observation but **not** in the network input. Depth reaches the policy only through features 11-13.
- Features 11-13 mix market cheapness with remaining position size.
- Feature 2 hard-codes a start price of 1,000, so any other price level needs rescaling.
- The previous action is encoded as an ordinal number although actions are categories.

## Actions

Eight: wait; buy 10, 25 or 50% of *remaining* on A or B; buy 25% on each. No fixed-quantity trade exists, so **no policy can follow an even schedule** and inventory never reaches zero by itself.

**The paper's "TWAP" is front-loaded.** It uses the smallest clip that keeps pace, and the smallest is 10% of remaining. It has bought 52% of the order after 7 steps and 88% after 20, then keeps trading tiny amounts and paying gas. The paper describes the rule, but the name suggests an even schedule.

## Completion and constraints

- `standard`: unfilled inventory is charged 2% of arrival value. Used in **training and checkpoint selection**.
- `forced_terminal`: after the last action, the rest is bought immediately, split across pools. Used for the **headline evaluation**.

## Reward

`reward = -(cash paid - quantity x arrival price + gas) / (50 x arrival price)`, with any terminal penalty on the last step. The undiscounted sum equals minus the implementation shortfall. Training multiplies rewards by 100, so **cost-to-go in bps = -100 x Q**. The objective is risk-neutral.

## Market rules

| Item | Value |
|---|---|
| Pools | Two constant-product pools, 1,000,000 X and 1,000 Y each |
| Dynamic buy fee | 30 bps + 0.01 x own imbalance - 0.005 x rival imbalance + 0.5 x (mid - oracle)/oracle, clipped to 1-500 bps |
| Sell fee | Same with the tilt reversed |
| Arbitrage | Every step, 10 bps CEX fee, 5 X gas, closed form to the fee-adjusted boundary |
| Noise flow | About 2 Y bought and 2 Y sold per step, softmax routing by cost |
| Agent gas | 2 X per pool per trade |

The agent cannot trade on the CEX, although the arbitrageur can at 10 bps.

## Training

| Item | Value |
|---|---|
| Network | 16-64-64-8 ReLU, 5,768 parameters |
| Method | DQN, no Double DQN, Huber loss, discount 1, Adam 1e-3, batch 64, replay 200,000, target sync 2,000 steps |
| Exploration | epsilon 1.0 to 0.05 over the first 60% of episodes |
| Episodes | 12,000, path seeds 1,000,000 + episode, framework seed 7 |
| Selection | Lowest mean cost on 50 validation seeds, checked every 500 episodes (24 looks) |
| Compute | 10-17 minutes per checkpoint, one CPU thread (from `train_seed_stability/summary.csv`) |

## Direction of the fee rule

The comment at the top of `src/sim/fee.rs` calls the rule a first-order approximation of the fees in arXiv:2603.09669. That is wrong about the direction. The rule shares their inputs and linear form, but a pool priced below the outside price lowers its buy fee here, while the cited equilibrium fees raise it to deter arbitrage. The file is left as imported so that its hash still matches the original. [Task 011](../research/task011/REPORT.md) reports the rules under reversed coefficients.
