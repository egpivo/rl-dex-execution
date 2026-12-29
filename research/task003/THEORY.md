# Inventory exposure and price drift: audit and derivation

## What the simulator does

| Question | Finding | Where |
|---|---|---|
| When does the controller act? | At step t it sees `S_t = prices[t]` and chooses an action; its fill is recorded against `S_t`. | `src/sim/env.rs`, `step` |
| When is the forced purchase made? | Inside the last step (t = H-1), after the ordinary fill, at the same `S_{H-1}`. | same |
| When does the oracle move? | After all trades of step t; fees are then updated with `S_{t+1}`. | same |
| Inventory just before the increment `S_{t+1} - S_t` | `R_{t+1}`: what is left **after** step t's trades. | same |
| Reported drift | `D = 1e4/(Q S_0) sum_t q_t (S_t - S_0)`, forced quantity included. | `drift_bps` |
| Oracle process | `S_{t+1} = S_t exp((mu - sigma^2/2) Delta + sigma sqrt(Delta) Z)`, mu = 0, path drawn in advance from its own seeded generator. | `src/sim/oracle.rs` |
| Can inventory anticipate the increment? | No. Policies read prices only up to t. Noise, arbitrage and priority draws use separate generators. | `env.rs`, `oracle.rs` |

"Independent" means separately seeded pseudo-random streams, not a proof of
independence. The path exists in memory before the episode, but no observation
exposes a future price.

The unit test `drift_is_post_action_inventory_times_next_increment` checks the
identity below on 150 episodes; `analyze.py` checks it on every evaluated one.

## Result

Let `q_t = R_t - R_{t+1}`, `R_0 = Q`, `R_H = 0`. Summation by parts gives, path
by path,

    D = 1e4/(Q S_0) * sum_{t=0}^{H-1} q_t (S_t - S_0)
      = 1e4/(Q S_0) * sum_{t=0}^{H-2} R_{t+1} (S_{t+1} - S_t).

Let F_t contain everything known after step t's trades and before the oracle
moves. `R_{t+1}` is F_t-measurable, `E[S_{t+1} - S_t | F_t] = 0` and
`E[(S_{t+1} - S_t)^2 | F_t] = S_t^2 (exp(sigma^2 Delta) - 1)`. The terms are
martingale differences, so `E[D] = 0` and

    Var(D) = 1e8 (exp(sigma^2 Delta) - 1) / (Q^2 S_0^2)
             * sum_{t=0}^{H-1} E[R_{t+1}^2 S_t^2].

**The proposed indexing is right**: inventory after the trades of step t, price
at step t. The t = H-1 term is zero because the order completes.

Replacing `S_t` by `S_0` and `exp(x) - 1` by x,

    Var(D) ~ 1e8 sigma^2 Delta H E[m],   m = (1/H) sum_{t=1}^{H} (R_t/Q)^2.

Here `1e8 sigma^2 Delta H = 2378`, and sigma sqrt(H Delta) is 0.49%, so the
error is small when inventory is not extremely price-sensitive: it comes from
`Cov(R_{t+1}^2, S_t^2)` and is measured, not assumed.

## What it does not say

- `m` is random: it differs by path because the policy reacts to the market.
  The variance formula needs its **expectation**. A path's own m is its realized
  exposure (up to scale, the predictable quadratic variation of its drift), not
  the variance of its outcome.
- It covers drift only. Shortfall also contains premium, fees and gas, which
  vary and covary with drift: `Var(IS) = Var(D) + Var(C) + 2 Cov(D, C)`.
- It is a second-moment result. It does not determine CVaR.
- It fails if the order is not completed (`R_H != 0`), if the price has a trend,
  or if inventory carries information about the next move.
- E[D] = 0 is a property of the model. A sample average is close to zero, not
  exactly zero.

## The risk-aware rule

The rule adds `(eta/1e4) Q S_t (R'/Q)^2 w(l)`, `w(l) = (l+1)(2l+1)/(6 l H)`:
eta times the part of m still to accrue if R' is run down linearly over the l
remaining increments. Given that run-down, `2378 (R'/Q)^2 w(l)` is approximately the variance
of the drift still to come, so `eta/2378` is a price of variance, in bps per bps^2. For normal costs, `J_lambda` puts that price at `2.063 lambda / (2 SD)`, or eta of about 30 at lambda = 0.25 and SD 20.

**Is it just another kappa?** The urgency term is linear in R' and grows like
1/l. The risk term is quadratic in R' and shrinks like l. For one state and one
pair of actions with leftovers R1 > R2, the risk term equals an increase in kappa of

    eta/(1e4 rho) * (R1 + R2)/Q * l w(l),

so at any single decision between two actions it can be mimicked, but the
required kappa depends on inventory, time and the pair of actions. With all of
the order left at t = 0 and eta = 240 it is about +38 between
waiting and buying 10%; late, with little left, it is close to zero. No single kappa
reproduces the rule. `results/reparam.csv` measures how close the best one gets.
