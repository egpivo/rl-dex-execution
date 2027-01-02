//! Execution policies over the discrete action space.
//!
//! These are the non-RL baselines. An RL agent plugs in through the same
//! trait (or through the JSON bridge in `export_rl_env`).

use crate::sim::env::{N_ACTIONS, Observation, action_spec};
use rand::Rng;
use rand::SeedableRng;
use rand::rngs::StdRng;

pub trait ExecutionPolicy {
    fn name(&self) -> &'static str;
    fn act(&mut self, obs: &Observation) -> usize;
    fn reset(&mut self) {}
    /// Fractions of remaining inventory to buy in each pool.
    fn fracs(&mut self, obs: &Observation) -> [f64; 2] {
        action_spec(self.act(obs)).1
    }
}

/// Liquidate as fast as the action set allows: 50% of remaining on the
/// better-quoted pool every step.
pub struct ImmediatePolicy;

fn best_pool_is_a(obs: &Observation) -> bool {
    // For a buy order the cheaper pool is better; est_slippage features are
    // already side-aware, so compare effective quotes directly via gaps+fees.
    let cost_a = obs.pool_a_oracle_gap_bps + obs.pool_a_fee_buy * 10_000.0;
    let cost_b = obs.pool_b_oracle_gap_bps + obs.pool_b_fee_buy * 10_000.0;
    cost_a <= cost_b
}

impl ExecutionPolicy for ImmediatePolicy {
    fn name(&self) -> &'static str {
        "immediate"
    }
    fn act(&mut self, obs: &Observation) -> usize {
        if obs.remaining_inventory <= 0.0 {
            return 0;
        }
        if best_pool_is_a(obs) { 5 } else { 6 }
    }
}

/// Steps left after this one, H - t - 1. Stops the program, in release builds
/// too, if the step lies outside the policy's horizon.
pub fn steps_left(horizon: usize, step: usize) -> usize {
    horizon
        .checked_sub(step + 1)
        .unwrap_or_else(|| panic!("step {step} is outside a horizon of {horizon}"))
}

/// Even schedule: with N steps left, execute 1/N of remaining inventory on
/// the better-quoted pool, using the smallest action size that keeps pace.
pub struct TwapPolicy {
    pub horizon: usize,
}

impl ExecutionPolicy for TwapPolicy {
    fn name(&self) -> &'static str {
        "twap"
    }
    fn act(&mut self, obs: &Observation) -> usize {
        if obs.remaining_inventory <= 0.0 {
            return 0;
        }
        let n_left = (self.horizon - obs.step).max(1) as f64;
        let frac = 1.0 / n_left;
        pick_size(frac, best_pool_is_a(obs))
    }
}

/// TWAP with `slices` purchases, at steps floor(k * horizon / slices).
///   G: the paper's TWAP on this clock: the smallest single-pool action that
///      keeps pace, in the better-quoted pool. 50 slices is `TwapPolicy`.
///   P, S, C: exactly equal slices, not limited to the action set. P buys in
///      the better-quoted pool, S half in each, C whichever of pool A, pool B
///      and the equal split has the lowest estimated cost including gas.
///   O: as C, with the cost-minimizing split in place of the equal one.
pub struct SlicedTwap {
    pub horizon: usize,
    pub slices: usize,
    pub route: char,
}

impl ExecutionPolicy for SlicedTwap {
    fn name(&self) -> &'static str {
        "sliced_twap"
    }
    fn act(&mut self, _: &Observation) -> usize {
        unimplemented!("not in the action set; use fracs")
    }
    fn fracs(&mut self, obs: &Observation) -> [f64; 2] {
        steps_left(self.horizon, obs.step);
        let due = |t: usize| (t * self.slices).div_ceil(self.horizon); // slices with step < t
        let k = due(obs.step);
        if due(obs.step + 1) == k || obs.remaining_inventory <= 0.0 {
            return [0.0, 0.0];
        }
        let left = self.slices - k;
        let a = best_pool_is_a(obs);
        if self.route == 'G' {
            return action_spec(pick_size(1.0 / left as f64, a)).1;
        }
        let f = if left == 1 {
            1.0
        } else {
            (1.0 / (self.slices as f64 * obs.remaining_frac)).min(1.0)
        };
        let one = if a { [f, 0.0] } else { [0.0, f] };
        let cost = |w: &[f64; 2]| {
            (0..2)
                .filter(|&i| w[i] > 0.0)
                .map(|i| {
                    pool_cost(obs, i == 0, w[i] * obs.remaining_inventory)
                        .map_or(f64::INFINITY, |c| c + obs.gas_cost)
                })
                .sum::<f64>()
        };
        match self.route {
            'P' => one,
            'S' => [f / 2.0, f / 2.0],
            'O' => {
                let r = obs.remaining_inventory;
                best_route(obs, f * r).1.map(|q| q / r)
            }
            'C' => [[f, 0.0], [0.0, f], [f / 2.0, f / 2.0]]
                .into_iter()
                .min_by(|x, y| cost(x).total_cmp(&cost(y)))
                .unwrap(),
            r => panic!("unknown route {r}"),
        }
    }
}

/// Cheapest way to buy `x` now, by estimated cost including gas: pool A,
/// pool B, or both with equal marginal cost. Returns (cost, quantities).
pub(crate) fn best_route(obs: &Observation, x: f64) -> (f64, [f64; 2]) {
    let y = [obs.pool_a_inventory_y, obs.pool_b_inventory_y];
    let root = [
        (obs.pool_a_mid / (1.0 - obs.pool_a_fee_buy)).sqrt(),
        (obs.pool_b_mid / (1.0 - obs.pool_b_fee_buy)).sqrt(),
    ];
    // marginal cost p y^2 / (y - q)^2 = m^2 in both pools
    let m = (y[0] * root[0] + y[1] * root[1]) / (y[0] + y[1] - x);
    let qa = y[0] * (1.0 - root[0] / m);
    let cost = |w: &[f64; 2]| {
        (0..2)
            .filter(|&i| w[i] > 0.0)
            .map(|i| pool_cost(obs, i == 0, w[i]).map_or(f64::INFINITY, |c| c + obs.gas_cost))
            .sum::<f64>()
    };
    let mut best = (f64::INFINITY, [0.0, 0.0]);
    for w in [[x, 0.0], [0.0, x], [qa, x - qa]] {
        if w[0] >= 0.0 && w[1] >= 0.0 {
            let c = cost(&w);
            if c < best.0 {
                best = (c, w);
            }
        }
    }
    best
}

/// The one-step rules without the action set: any purchase in steps of 1% of
/// the order, or all that is left, routed by `best_route`. The charge on the
/// remaining share x is (chi/1e4) Q S x^2 / l (quadratic urgency) or
/// kappa * 0.02 Q S x / l (the published lookahead).
pub struct FreeLookahead {
    pub horizon: usize,
    pub kappa: f64,
    pub chi: f64,
}

impl ExecutionPolicy for FreeLookahead {
    fn name(&self) -> &'static str {
        "free_lookahead"
    }
    fn act(&mut self, _: &Observation) -> usize {
        unimplemented!("not in the action set; use fracs")
    }
    fn fracs(&mut self, obs: &Observation) -> [f64; 2] {
        let r = obs.remaining_inventory;
        if r <= 1e-9 {
            return [0.0, 0.0];
        }
        let l = steps_left(self.horizon, obs.step);
        if l == 0 {
            return best_route(obs, r).1.map(|q| q / r);
        }
        let (q, s) = (r / obs.remaining_frac, obs.oracle_price);
        let charge = |x: f64| q * s * x * (self.kappa * 0.02 + self.chi / 1e4 * x) / l as f64;
        let mut best = (charge(obs.remaining_frac), [0.0, 0.0]);
        let mut k = 1;
        loop {
            let share = (k as f64 / 100.0).min(obs.remaining_frac);
            let (c, w) = best_route(obs, share * q);
            let v = c - share * q * s + charge(obs.remaining_frac - share);
            if v < best.0 {
                best = (v, w);
            }
            if share >= obs.remaining_frac {
                break;
            }
            k += 1;
        }
        best.1.map(|w| w / r)
    }
}

fn pick_size(frac: f64, pool_a: bool) -> usize {
    // Smallest available size >= needed fraction of remaining.
    if frac <= 0.10 {
        if pool_a { 1 } else { 2 }
    } else if frac <= 0.25 {
        if pool_a { 3 } else { 4 }
    } else if pool_a {
        5
    } else {
        6
    }
}

/// Greedy router: fixed 25% clip each step, routed to whichever pool has the
/// lower estimated all-in cost right now; waits only if quotes are worse than
/// the terminal penalty would be.
pub struct MyopicRouterPolicy;

impl ExecutionPolicy for MyopicRouterPolicy {
    fn name(&self) -> &'static str {
        "myopic_router"
    }
    fn act(&mut self, obs: &Observation) -> usize {
        if obs.remaining_inventory <= 0.0 {
            return 0;
        }
        if best_pool_is_a(obs) { 3 } else { 4 }
    }
}

/// Estimated all-in X cost (fee included, gas excluded) to buy `qty` on a
/// pool reconstructed from observation fields (mid, Y inventory, buy fee).
/// Baselines only see decision-time state; no future information.
fn est_buy_cost(mid: f64, reserve_y: f64, fee_buy: f64, qty: f64) -> Option<f64> {
    if qty <= 0.0 || qty >= reserve_y {
        return None;
    }
    let reserve_x = mid * reserve_y;
    let dx_net = reserve_x * qty / (reserve_y - qty);
    Some(dx_net / (1.0 - fee_buy))
}

pub(crate) fn pool_cost(obs: &Observation, pool_a: bool, qty: f64) -> Option<f64> {
    if pool_a {
        est_buy_cost(
            obs.pool_a_mid,
            obs.pool_a_inventory_y,
            obs.pool_a_fee_buy,
            qty,
        )
    } else {
        est_buy_cost(
            obs.pool_b_mid,
            obs.pool_b_inventory_y,
            obs.pool_b_fee_buy,
            qty,
        )
    }
}

/// Cost of an action (premium over oracle, gas included) plus the fraction
/// of remaining it executes. Buy-side only; all closed-loop orders are buys.
fn action_cost(obs: &Observation, action: usize) -> Option<(f64, f64)> {
    let (_, fracs) = crate::sim::env::action_spec(action);
    let mut cost = 0.0;
    for (i, &frac) in fracs.iter().enumerate() {
        if frac == 0.0 {
            continue;
        }
        let q = obs.remaining_inventory * frac;
        let c = pool_cost(obs, i == 0, q)?;
        cost += c - q * obs.oracle_price + obs.gas_cost;
    }
    Some((cost, fracs[0] + fracs[1]))
}

/// TWAP completion schedule, but each slice goes to whichever single pool
/// (or the 50/50 split when the pace allows) has the lowest estimated
/// all-in per-unit cost, gas included.
pub struct FeeAwareTwapPolicy {
    pub horizon: usize,
}

impl ExecutionPolicy for FeeAwareTwapPolicy {
    fn name(&self) -> &'static str {
        "fee_aware_twap"
    }
    fn act(&mut self, obs: &Observation) -> usize {
        if obs.remaining_inventory <= 1e-9 {
            return 0;
        }
        let n_left = (self.horizon - obs.step).max(1) as f64;
        let frac = 1.0 / n_left;
        let base = pick_size(frac, true); // size class on pool A
        // candidates at the same pace: A, B, and split if pace >= 50%
        let mut candidates = vec![base, base + 1];
        if base == 5 {
            candidates.push(7);
        }
        candidates
            .into_iter()
            .filter_map(|a| {
                let (cost, f) = action_cost(obs, a)?;
                let per_unit = cost / (obs.remaining_inventory * f);
                Some((a, per_unit))
            })
            .min_by(|x, y| x.1.total_cmp(&y.1))
            .map(|(a, _)| a)
            .unwrap_or(base)
    }
}

/// One-step lookahead over all discrete actions: immediate execution premium
/// (vs current oracle, gas included) plus an urgency carry term for the
/// inventory left after the action. kappa is tuned on validation seeds.
/// Uses only decision-time quotes; no peeking at future shocks.
pub struct LookaheadPolicy {
    pub horizon: usize,
    pub kappa: f64,
    pub unfinished_penalty: f64,
}

impl ExecutionPolicy for LookaheadPolicy {
    fn name(&self) -> &'static str {
        "lookahead"
    }
    fn act(&mut self, obs: &Observation) -> usize {
        if obs.remaining_inventory <= 1e-9 {
            return 0;
        }
        let n_left = (self.horizon - obs.step).max(1);
        let mut best = (0usize, f64::INFINITY);
        for action in 0..N_ACTIONS {
            let Some((exec_cost, f)) = action_cost(obs, action) else {
                continue;
            };
            let remaining_after = obs.remaining_inventory * (1.0 - f);
            let penalty_value = self.unfinished_penalty * obs.oracle_price * remaining_after;
            let carry = if n_left <= 1 {
                penalty_value // last step: full terminal penalty is real
            } else {
                self.kappa * penalty_value / (n_left - 1) as f64
            };
            let total = exec_cost + carry;
            if total < best.1 {
                best = (action, total);
            }
        }
        best.0
    }
}

/// Uniform random action, seeded.
pub struct RandomPolicy {
    rng: StdRng,
    seed: u64,
}

impl RandomPolicy {
    pub fn new(seed: u64) -> Self {
        Self {
            rng: StdRng::seed_from_u64(seed),
            seed,
        }
    }
}

impl ExecutionPolicy for RandomPolicy {
    fn name(&self) -> &'static str {
        "random"
    }
    fn act(&mut self, _obs: &Observation) -> usize {
        self.rng.gen_range(0..N_ACTIONS)
    }
    fn reset(&mut self) {
        self.rng = StdRng::seed_from_u64(self.seed);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::sim::env::{EnvConfig, ExecEnv, MarketMode};

    /// The closed-form split is as cheap as the best of a fine grid.
    #[test]
    fn best_route_matches_a_grid() {
        for seed in 0..20 {
            let mut e = ExecEnv::new(EnvConfig::baseline(MarketMode::DynamicDuopoly, seed));
            while !e.is_done() {
                let o = e.observe();
                for x in [0.5, 5.0, 40.0] {
                    let (c, w) = best_route(&o, x);
                    assert!((w[0] + w[1] - x).abs() < 1e-9);
                    let g = (0..=1000)
                        .map(|i| [x * i as f64 / 1000.0, x * (1000 - i) as f64 / 1000.0])
                        .map(|q| {
                            (0..2)
                                .filter(|&i| q[i] > 0.0)
                                .map(|i| pool_cost(&o, i == 0, q[i]).unwrap() + o.gas_cost)
                                .sum::<f64>()
                        })
                        .fold(f64::INFINITY, f64::min);
                    assert!(c <= g + 1e-9 && c >= g - 0.01, "{c} {g}");
                }
                e.step(if e.logs().len() % 7 == 0 { 3 } else { 0 });
            }
        }
    }
}
