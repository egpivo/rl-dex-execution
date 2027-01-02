//! Task 007: one-step lookahead with a complete quadratic continuation cost.
//!
//!   score = premium and gas now
//!         + (alpha/1e4) * S * R' + (chi/1e4) * Q * S * (R'/Q)^2 / l,   l >= 1
//!
//! This is the minimum cost of buying R' in l equal parts when each trade q
//! costs alpha*q + beta*q^2. alpha = 0 is the quadratic-urgency rule of the
//! paper, which leaves the linear part out. At l = 0 the charge is not
//! evaluated and the published terminal charge ranks the actions; the market's
//! forced completion buys what is left after the last action.

use crate::sim::env::{N_ACTIONS, Observation, action_spec};
use crate::sim::execution_agent::{ExecutionPolicy, steps_left};
use crate::sim::risk_lookahead::RiskAwareLookahead;

pub struct ContinuationLookahead {
    base: RiskAwareLookahead,
    alpha: f64,
    chi: f64,
}

impl ContinuationLookahead {
    pub fn new(horizon: usize, alpha: f64, chi: f64) -> Self {
        Self {
            base: RiskAwareLookahead {
                horizon,
                kappa: 0.0,
                eta: 0.0,
                unfinished_penalty: 0.02,
            },
            alpha,
            chi,
        }
    }
}

impl ExecutionPolicy for ContinuationLookahead {
    fn name(&self) -> &'static str {
        "continuation_lookahead"
    }
    fn act(&mut self, obs: &Observation) -> usize {
        let l = steps_left(self.base.horizon, obs.step);
        if obs.remaining_inventory <= 1e-9 {
            return 0;
        }
        let (a, c) = if l == 0 {
            (0.0, 0.0)
        } else {
            (self.alpha, self.chi / l as f64)
        };
        let unit = obs.remaining_inventory / obs.remaining_frac * obs.oracle_price / 10_000.0;
        let mut best = (0usize, f64::INFINITY);
        for i in 0..N_ACTIONS {
            let (_, fr) = action_spec(i);
            let x = obs.remaining_frac * (1.0 - (fr[0] + fr[1]));
            if let Some(v) = self.base.score(obs, i).map(|v| v + unit * x * (a + c * x))
                && v < best.1
            {
                best = (i, v);
            }
        }
        best.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::sim::charge_forms::{ChargedLookahead, Form};
    use crate::sim::env::{AgentOrder, CompletionRule, EnvConfig, ExecEnv, MarketMode};

    #[test]
    fn without_the_linear_part_it_is_the_quadratic_urgency_rule() {
        let eta = 480.0;
        let mut old = ChargedLookahead::new(Form::QuadraticInverse, 0.0, eta);
        let mut new = ContinuationLookahead::new(50, 0.0, eta * Form::QuadraticInverse.scale(50));
        let mut lin = ContinuationLookahead::new(50, 40.0, 500.0);
        let mut differs = false;
        for quantity in [5.0, 50.0, 100.0] {
            for seed in 30_000..30_040 {
                let mut cfg = EnvConfig::baseline(MarketMode::DynamicDuopoly, seed);
                cfg.agent_order = AgentOrder::After;
                cfg.completion_rule = CompletionRule::ForcedTerminal;
                cfg.order.quantity = quantity;
                let mut e = ExecEnv::new(cfg);
                while !e.is_done() {
                    let o = e.observe();
                    let a = old.act(&o);
                    assert_eq!(a, new.act(&o));
                    differs |= a != lin.act(&o);
                    e.step(a);
                }
            }
        }
        assert!(differs);
    }

    const HORIZONS: [usize; 4] = [15, 30, 50, 90];

    fn env(h: usize, order: AgentOrder, seed: u64) -> ExecEnv {
        let mut c = EnvConfig::baseline(MarketMode::DynamicDuopoly, seed);
        c.order.horizon = h;
        c.agent_order = order;
        c.completion_rule = CompletionRule::ForcedTerminal;
        ExecEnv::new(c)
    }

    /// Every action's score, from its definition; the rule takes the lowest.
    fn by_hand(o: &Observation, h: usize, chi: f64) -> usize {
        let l = h - 1 - o.step;
        let v = |i: usize| {
            let f = action_spec(i).1;
            let (r, s) = (o.remaining_inventory, o.oracle_price);
            let pools = [
                (o.pool_a_inventory_y, o.pool_a_mid, o.pool_a_fee_buy),
                (o.pool_b_inventory_y, o.pool_b_mid, o.pool_b_fee_buy),
            ];
            let now: f64 = (0..2)
                .filter(|&k| f[k] > 0.0)
                .map(|k| {
                    let (y, p, fee) = pools[k];
                    let q = r * f[k];
                    p * y * q / (y - q) / (1.0 - fee) - q * s + o.gas_cost
                })
                .sum();
            let left = r * (1.0 - f[0] - f[1]);
            now + if l == 0 {
                0.02 * s * left
            } else {
                chi / 1e4 * 50.0 * s * (left / 50.0).powi(2) / l as f64
            }
        };
        (0..N_ACTIONS)
            .min_by(|&a, &b| v(a).total_cmp(&v(b)))
            .unwrap()
    }

    /// First to last step at every horizon: the scores are those of the
    /// definition, the last action does not depend on chi, what it leaves is
    /// bought by forced completion, and every order is completed.
    #[test]
    fn horizons_and_the_final_step() {
        for h in HORIZONS {
            let mut left_over = 0;
            for order in [AgentOrder::Before, AgentOrder::Random, AgentOrder::After] {
                for seed in 30_000..30_020 {
                    let chi = 1500.0;
                    let mut p = ContinuationLookahead::new(h, 0.0, chi);
                    let mut e = env(h, order, seed);
                    while !e.is_done() {
                        let o = e.observe();
                        let a = p.act(&o);
                        assert_eq!(a, by_hand(&o, h, chi), "H {h} step {}", o.step);
                        if o.step == h - 1 {
                            for c in [0.0, 1.0, 1e9] {
                                assert_eq!(a, ContinuationLookahead::new(h, 70.0, c).act(&o));
                            }
                        }
                        e.step(a);
                        let g = e.logs().last().unwrap();
                        let f = action_spec(a).1;
                        let rest = o.remaining_inventory * (1.0 - f[0] - f[1]);
                        if o.step == h - 1 && rest > 1e-9 {
                            left_over += 1;
                            assert!(
                                (g.agent_qty_a - o.remaining_inventory * f[0] - rest / 2.0).abs()
                                    < 1e-9
                            );
                            assert!(g.remaining_after.abs() < 1e-9);
                        } else if o.step < h - 1 {
                            assert!((g.remaining_after - rest).abs() < 1e-9);
                        }
                    }
                    let s = e.summary("t");
                    assert_eq!(e.logs().len(), h);
                    assert_eq!((s.n_steps, e.logs()[h - 1].step), (h, h - 1));
                    assert!((s.completion_rate - 1.0).abs() < 1e-9);
                    assert_eq!(s.terminal_penalty_bps, 0.0);
                }
            }
            assert!(left_over > 0);
        }
    }

    /// An order bought completely before the last step stays at zero.
    #[test]
    fn nothing_left_means_no_action() {
        for h in HORIZONS {
            let mut p = ContinuationLookahead::new(h, 0.0, 1500.0);
            let mut e = env(h, AgentOrder::Before, 30_000);
            e.step_fracs([0.5, 0.5]);
            while !e.is_done() {
                let a = p.act(&e.observe());
                assert_eq!(a, 0);
                e.step(a);
            }
            let s = e.summary("t");
            assert_eq!(s.forced_terminal_cost_bps, 0.0);
            assert!((s.completion_rate - 1.0).abs() < 1e-9);
        }
    }

    /// Run in debug and release builds: a plain subtraction would wrap around.
    #[test]
    fn a_step_outside_the_horizon_stops_the_program() {
        for h in HORIZONS {
            for (step, ok) in [(0, true), (h - 1, true), (h, false), (h + 40, false)] {
                for remaining in [50.0, 0.0] {
                    let r = std::panic::catch_unwind(|| {
                        let mut o = env(h, AgentOrder::Before, 30_000).observe();
                        o.step = step;
                        o.remaining_inventory = remaining;
                        ContinuationLookahead::new(h, 0.0, 1500.0).act(&o)
                    });
                    assert_eq!(r.is_ok(), ok, "H {h} step {step}");
                }
            }
        }
    }

    /// The closed form is the best split over a fine grid, for l = 2.
    #[test]
    fn equal_parts_minimize_the_convex_cost() {
        let (alpha, beta, r) = (30.0, 500.0, 0.7);
        let c = |q: f64| alpha * q + beta * q * q;
        let best = (0..=7000)
            .map(|i| i as f64 / 1e4)
            .map(|q| c(q) + c(r - q))
            .fold(f64::INFINITY, f64::min);
        assert!((best - (alpha * r + beta * r * r / 2.0)).abs() < 1e-9);
    }
}
