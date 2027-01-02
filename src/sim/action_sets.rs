//! Task 010: action sets for learners and rules that can split small purchases.
//!
//!   Original: the eight actions of `env::action_spec`.
//!   Split:    those eight, plus 10% and 25% of what is left, half in each pool.
//!   Sizes:    a share of the *order* from `SIZES` (or all that is left, if
//!             less), by the cheapest estimated route (`best_route`).

use crate::sim::env::{N_ACTIONS, Observation, action_spec};
use crate::sim::execution_agent::{ExecutionPolicy, best_route, pool_cost, steps_left};

pub const SIZES: [f64; 15] = [
    0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20, 0.30, 0.50, 1.0,
];

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum ActionSet {
    Original,
    Split,
    Sizes,
}

impl ActionSet {
    pub fn parse(s: &str) -> Self {
        match s {
            "original" => ActionSet::Original,
            "split" => ActionSet::Split,
            "sizes" => ActionSet::Sizes,
            _ => panic!("unknown action set {s}"),
        }
    }
    pub fn len(self) -> usize {
        match self {
            ActionSet::Original => N_ACTIONS,
            ActionSet::Split => N_ACTIONS + 2,
            ActionSet::Sizes => SIZES.len(),
        }
    }
    /// Fractions of remaining inventory to buy in each pool.
    pub fn fracs(self, action: usize, obs: &Observation) -> [f64; 2] {
        assert!(action < self.len());
        match (self, action) {
            (ActionSet::Sizes, a) => {
                let r = obs.remaining_inventory;
                if a == 0 || r <= 1e-9 {
                    return [0.0, 0.0];
                }
                let x = r * (SIZES[a] / obs.remaining_frac).min(1.0);
                best_route(obs, x).1.map(|q| q / r)
            }
            (ActionSet::Split, 8) => [0.05, 0.05],
            (ActionSet::Split, 9) => [0.125, 0.125],
            (_, a) => action_spec(a).1,
        }
    }
}

/// The one-step rules on an action set: linear (`kappa`) or quadratic (`chi`)
/// urgency, and the published terminal charge at the last step.
pub struct SetLookahead {
    pub set: ActionSet,
    pub horizon: usize,
    pub kappa: f64,
    pub chi: f64,
}

impl ExecutionPolicy for SetLookahead {
    fn name(&self) -> &'static str {
        "set_lookahead"
    }
    fn act(&mut self, obs: &Observation) -> usize {
        let r = obs.remaining_inventory;
        if r <= 1e-9 {
            return 0;
        }
        let l = steps_left(self.horizon, obs.step);
        let (q, s) = (r / obs.remaining_frac, obs.oracle_price);
        let mut best = (0, f64::INFINITY);
        for a in 0..self.set.len() {
            let w = self.set.fracs(a, obs);
            let mut v = 0.0;
            for i in 0..2 {
                if w[i] > 0.0 {
                    v += pool_cost(obs, i == 0, r * w[i]).unwrap_or(f64::INFINITY) - r * w[i] * s
                        + obs.gas_cost;
                }
            }
            let x = obs.remaining_frac * (1.0 - (w[0] + w[1]));
            v += if l == 0 {
                0.02 * q * s * x
            } else {
                q * s * x * (0.02 * self.kappa + self.chi / 1e4 * x) / l as f64
            };
            if v < best.1 {
                best = (a, v);
            }
        }
        best.0
    }
    fn fracs(&mut self, obs: &Observation) -> [f64; 2] {
        let a = self.act(obs);
        self.set.fracs(a, obs)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::sim::continuation::ContinuationLookahead;
    use crate::sim::env::{AgentOrder, CompletionRule, EnvConfig, ExecEnv, MarketMode};

    fn env(seed: u64) -> ExecEnv {
        let mut c = EnvConfig::baseline(MarketMode::DynamicDuopoly, seed);
        c.agent_order = AgentOrder::After;
        c.completion_rule = CompletionRule::ForcedTerminal;
        ExecEnv::new(c)
    }

    #[test]
    fn on_the_original_set_it_is_the_published_form() {
        let mut new = SetLookahead {
            set: ActionSet::Original,
            horizon: 50,
            kappa: 0.0,
            chi: 2209.0,
        };
        let mut old = ContinuationLookahead::new(50, 0.0, 2209.0);
        for seed in 30_000..30_040 {
            let mut e = env(seed);
            while !e.is_done() {
                let o = e.observe();
                assert_eq!(new.act(&o), old.act(&o));
                e.step(old.act(&o));
            }
        }
    }

    #[test]
    fn sizes_are_shares_of_the_order_and_never_oversell() {
        for seed in 30_000..30_020 {
            let mut e = env(seed);
            while !e.is_done() {
                let o = e.observe();
                for a in 0..SIZES.len() {
                    let w = ActionSet::Sizes.fracs(a, &o);
                    let bought = (w[0] + w[1]) * o.remaining_frac;
                    assert!((bought - SIZES[a].min(o.remaining_frac)).abs() < 1e-9);
                    assert!(w[0] >= 0.0 && w[1] >= 0.0);
                }
                let w = ActionSet::Sizes.fracs(8, &o);
                e.step_fracs(w);
            }
        }
    }
}
