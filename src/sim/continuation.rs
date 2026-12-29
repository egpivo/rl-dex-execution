//! Task 007: one-step lookahead with a complete quadratic continuation cost.
//!
//!   score = premium and gas now
//!         + (alpha/1e4) * S * R' + (chi/1e4) * Q * S * (R'/Q)^2 / l,   l >= 1
//!
//! This is the minimum cost of buying R' in l equal parts when each trade q
//! costs alpha*q + beta*q^2. alpha = 0 is the quadratic-urgency rule of the
//! paper, which leaves the linear part out. At l = 0 the published terminal
//! charge applies.

use crate::sim::env::{N_ACTIONS, Observation, action_spec};
use crate::sim::execution_agent::ExecutionPolicy;
use crate::sim::risk_lookahead::RiskAwareLookahead;

pub struct ContinuationLookahead {
    base: RiskAwareLookahead,
    alpha: f64,
    chi: f64,
}

impl ContinuationLookahead {
    pub fn new(alpha: f64, chi: f64) -> Self {
        Self {
            base: RiskAwareLookahead {
                horizon: 50,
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
        if obs.remaining_inventory <= 1e-9 {
            return 0;
        }
        let l = self.base.horizon - obs.step - 1;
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
        let mut new = ContinuationLookahead::new(0.0, eta * Form::QuadraticInverse.scale(50));
        let mut lin = ContinuationLookahead::new(40.0, 500.0);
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
