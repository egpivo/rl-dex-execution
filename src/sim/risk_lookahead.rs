//! Inventory-risk-adjusted one-step lookahead (Task 003 benchmark).
//!
//! Adds one term to the published `LookaheadPolicy`, which is not modified.
//! For an action leaving R' units with l = H - t - 1 oracle increments still
//! to come before the last decision, the score is
//!
//!   execution premium + kappa * rho * S * R' / l
//!     + (eta / 1e4) * Q * S * (R'/Q)^2 * w(l),
//!   w(l) = (1/H) * sum_{j=0}^{l-1} (1 - j/l)^2 = (l+1)(2l+1) / (6 l H).
//!
//! w(l) is the share of (1/H) sum (R/Q)^2 still to accrue if R' is run down
//! linearly, so eta has the units of the objective
//! E[IS + (eta/H) sum (R/Q)^2]: bps of order notional for holding the whole
//! order over the whole horizon. eta = 0 is the published rule.

use crate::sim::env::{N_ACTIONS, Observation, action_spec};
use crate::sim::execution_agent::{ExecutionPolicy, pool_cost};

pub struct RiskAwareLookahead {
    pub horizon: usize,
    pub kappa: f64,
    pub eta: f64,
    pub unfinished_penalty: f64,
}

/// Exposure still to accrue per unit of (R'/Q)^2, under a linear run-down.
pub fn exposure_weight(l: usize, horizon: usize) -> f64 {
    if l == 0 {
        return 0.0;
    }
    let l = l as f64;
    (l + 1.0) * (2.0 * l + 1.0) / (6.0 * l * horizon as f64)
}

impl RiskAwareLookahead {
    /// Score of an action in X units, or None if a pool cannot fill it.
    pub fn score(&self, obs: &Observation, action: usize) -> Option<f64> {
        let (_, fracs) = action_spec(action);
        let mut cost = 0.0;
        for (i, &frac) in fracs.iter().enumerate() {
            if frac == 0.0 {
                continue;
            }
            let q = obs.remaining_inventory * frac;
            cost += pool_cost(obs, i == 0, q)? - q * obs.oracle_price + obs.gas_cost;
        }
        let f = fracs[0] + fracs[1];
        let n_left = (self.horizon - obs.step).max(1);
        let penalty =
            self.unfinished_penalty * obs.oracle_price * (obs.remaining_inventory * (1.0 - f));
        let carry = if n_left <= 1 {
            penalty
        } else {
            self.kappa * penalty / (n_left - 1) as f64
        };
        let order = obs.remaining_inventory / obs.remaining_frac;
        let share = obs.remaining_frac * (1.0 - f);
        let risk = self.eta / 10_000.0
            * order
            * obs.oracle_price
            * share
            * share
            * exposure_weight(n_left - 1, self.horizon);
        Some(cost + carry + risk)
    }
}

impl ExecutionPolicy for RiskAwareLookahead {
    fn name(&self) -> &'static str {
        "risk_lookahead"
    }
    fn act(&mut self, obs: &Observation) -> usize {
        if obs.remaining_inventory <= 1e-9 {
            return 0;
        }
        let mut best = (0usize, f64::INFINITY);
        for a in 0..N_ACTIONS {
            if let Some(v) = self.score(obs, a)
                && v < best.1
            {
                best = (a, v);
            }
        }
        best.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::sim::env::{AgentOrder, CompletionRule, EnvConfig, ExecEnv, MarketMode};
    use crate::sim::execution_agent::LookaheadPolicy;

    const ORDERS: [AgentOrder; 3] = [AgentOrder::Before, AgentOrder::Random, AgentOrder::After];

    fn env(seed: u64, order: AgentOrder) -> ExecEnv {
        let mut cfg = EnvConfig::baseline(MarketMode::DynamicDuopoly, seed);
        cfg.agent_order = order;
        cfg.completion_rule = CompletionRule::ForcedTerminal;
        ExecEnv::new(cfg)
    }

    fn rule(kappa: f64, eta: f64) -> RiskAwareLookahead {
        RiskAwareLookahead {
            horizon: 50,
            kappa,
            eta,
            unfinished_penalty: 0.02,
        }
    }

    #[test]
    fn zero_eta_is_the_published_rule() {
        for order in ORDERS {
            for kappa in [4.0, 8.0, 16.0, 32.0] {
                for seed in 30_000..30_020 {
                    let mut e = env(seed, order);
                    let mut old = LookaheadPolicy {
                        horizon: 50,
                        kappa,
                        unfinished_penalty: 0.02,
                    };
                    let mut new = rule(kappa, 0.0);
                    while !e.is_done() {
                        let o = e.observe();
                        let a = old.act(&o);
                        assert_eq!(a, new.act(&o));
                        e.step(a);
                    }
                }
            }
        }
    }

    #[test]
    fn exposure_weight_matches_the_run_down_sum() {
        for l in 0..50usize {
            let sum: f64 = (0..l).map(|j| (1.0 - j as f64 / l as f64).powi(2)).sum();
            assert!((exposure_weight(l, 50) - sum / 50.0).abs() < 1e-12);
        }
    }

    #[test]
    fn penalty_has_the_stated_units_and_depends_on_the_action() {
        let o = env(30_000, AgentOrder::Before).observe();
        let extra =
            |a| rule(16.0, 100.0).score(&o, a).unwrap() - rule(16.0, 0.0).score(&o, a).unwrap();
        // waiting at t = 0 leaves the whole order: eta * w(49) bps of notional
        let bps = extra(0) / (50.0 * o.oracle_price) * 10_000.0;
        assert!((bps - 100.0 * exposure_weight(49, 50)).abs() < 1e-9);
        assert!((extra(1) / extra(0) - 0.81).abs() < 1e-9);
        assert!((extra(5) / extra(0) - 0.25).abs() < 1e-9);
    }

    #[test]
    fn penalty_vanishes_at_the_last_decision() {
        let mut e = env(30_001, AgentOrder::After);
        for _ in 0..49 {
            e.step(0);
        }
        let o = e.observe();
        for a in 0..N_ACTIONS {
            assert_eq!(rule(16.0, 0.0).score(&o, a), rule(16.0, 400.0).score(&o, a));
        }
    }

    /// Drift identity: D = sum_t R_{t+1} (S_{t+1} - S_t) / (Q S_0) when the
    /// order completes, with R_{t+1} the inventory left after step t.
    #[test]
    fn drift_is_post_action_inventory_times_next_increment() {
        for order in ORDERS {
            for seed in 30_000..30_050 {
                let mut e = env(seed, order);
                let mut p = rule(8.0, 40.0);
                while !e.is_done() {
                    let a = p.act(&e.observe());
                    e.step(a);
                }
                let l = e.logs();
                let d: f64 = l
                    .windows(2)
                    .map(|w| w[0].remaining_after * (w[1].oracle_price - w[0].oracle_price))
                    .sum::<f64>()
                    / (50.0 * l[0].oracle_price)
                    * 10_000.0;
                assert!(l.last().unwrap().remaining_after.abs() < 1e-9);
                assert!((d - e.summary("x").drift_bps).abs() < 1e-6);
            }
        }
    }
}
