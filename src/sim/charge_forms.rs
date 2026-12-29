//! Task 005A: lookahead with one additional inventory charge, 2 x 2 forms.
//!
//!   score = published score + (eta/1e4) * Q * S * c * f(x') * g(l)
//!
//! x' = R'/Q after the action, l = H - t - 1, and the charge is zero at l = 0.
//!   f: linear x' or quadratic x'^2;  g: 1/l or the Task 003 profile w(l).
//! c sets a common scale: the marginal charge df/dx' * g, averaged over a
//! uniform run-down (x' = l/H, l = 1..H-1), equals that of the Task 003 rule,
//! for which c = 1. Linear with 1/l is the published rule with a larger kappa.

use crate::sim::env::{N_ACTIONS, Observation, action_spec};
use crate::sim::execution_agent::ExecutionPolicy;
use crate::sim::risk_lookahead::{RiskAwareLookahead, exposure_weight};

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Form {
    LinearInverse,
    LinearProfile,
    QuadraticInverse,
    QuadraticProfile,
}

impl Form {
    pub const ALL: [Form; 4] = [
        Form::LinearInverse,
        Form::LinearProfile,
        Form::QuadraticInverse,
        Form::QuadraticProfile,
    ];
    pub fn name(self) -> &'static str {
        match self {
            Form::LinearInverse => "LI",
            Form::LinearProfile => "LW",
            Form::QuadraticInverse => "QI",
            Form::QuadraticProfile => "QW",
        }
    }
    pub fn parse(s: &str) -> Form {
        *Form::ALL.iter().find(|f| f.name() == s).expect("form")
    }
    fn quadratic(self) -> bool {
        matches!(self, Form::QuadraticInverse | Form::QuadraticProfile)
    }
    fn time(self, l: usize, h: usize) -> f64 {
        match self {
            _ if l == 0 => 0.0,
            Form::LinearInverse | Form::QuadraticInverse => 1.0 / l as f64,
            _ => exposure_weight(l, h),
        }
    }
    fn mean_marginal(self, h: usize) -> f64 {
        (1..h)
            .map(|l| {
                let slope = if self.quadratic() {
                    2.0 * l as f64 / h as f64
                } else {
                    1.0
                };
                slope * self.time(l, h)
            })
            .sum::<f64>()
            / (h - 1) as f64
    }
    pub fn scale(self, h: usize) -> f64 {
        Form::QuadraticProfile.mean_marginal(h) / self.mean_marginal(h)
    }
}

pub struct ChargedLookahead {
    base: RiskAwareLookahead,
    form: Form,
    eta: f64,
    scale: f64,
}

impl ChargedLookahead {
    pub fn new(form: Form, kappa: f64, eta: f64) -> Self {
        let base = RiskAwareLookahead {
            horizon: 50,
            kappa,
            eta: 0.0,
            unfinished_penalty: 0.02,
        };
        Self {
            base,
            form,
            eta,
            scale: form.scale(50),
        }
    }
}

impl ExecutionPolicy for ChargedLookahead {
    fn name(&self) -> &'static str {
        "charged_lookahead"
    }
    fn act(&mut self, obs: &Observation) -> usize {
        if obs.remaining_inventory <= 1e-9 {
            return 0;
        }
        let h = self.base.horizon;
        let order = obs.remaining_inventory / obs.remaining_frac;
        let k = self.eta / 10_000.0
            * order
            * obs.oracle_price
            * self.scale
            * self.form.time(h - obs.step - 1, h);
        let mut best = (0usize, f64::INFINITY);
        for a in 0..N_ACTIONS {
            let (_, fr) = action_spec(a);
            let x = obs.remaining_frac * (1.0 - (fr[0] + fr[1]));
            let f = if self.form.quadratic() { x * x } else { x };
            if let Some(v) = self.base.score(obs, a).map(|v| v + k * f)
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

    fn walk(mut check: impl FnMut(&Observation) -> usize) {
        for order in [AgentOrder::Before, AgentOrder::Random, AgentOrder::After] {
            for seed in 30_000..30_040 {
                let mut cfg = EnvConfig::baseline(MarketMode::DynamicDuopoly, seed);
                cfg.agent_order = order;
                cfg.completion_rule = CompletionRule::ForcedTerminal;
                let mut e = ExecEnv::new(cfg);
                while !e.is_done() {
                    let a = check(&e.observe());
                    e.step(a);
                }
            }
        }
    }

    #[test]
    fn quadratic_profile_is_the_task003_rule() {
        let mut new = ChargedLookahead::new(Form::QuadraticProfile, 3.0, 240.0);
        let mut old = RiskAwareLookahead {
            horizon: 50,
            kappa: 3.0,
            eta: 240.0,
            unfinished_penalty: 0.02,
        };
        assert!((Form::QuadraticProfile.scale(50) - 1.0).abs() < 1e-12);
        walk(|o| {
            let a = old.act(o);
            assert_eq!(a, new.act(o));
            a
        });
    }

    #[test]
    fn linear_inverse_is_the_published_rule_with_larger_kappa() {
        let eta = 100.0;
        let mut new = ChargedLookahead::new(Form::LinearInverse, 4.0, eta);
        let mut old = LookaheadPolicy {
            horizon: 50,
            kappa: 4.0 + eta * Form::LinearInverse.scale(50) / (1e4 * 0.02),
            unfinished_penalty: 0.02,
        };
        walk(|o| {
            let a = old.act(o);
            assert_eq!(a, new.act(o));
            a
        });
    }

    #[test]
    fn zero_eta_nests_the_published_rule_and_forms_differ_otherwise() {
        let mut old = LookaheadPolicy {
            horizon: 50,
            kappa: 8.0,
            unfinished_penalty: 0.02,
        };
        let mut zero = Form::ALL.map(|f| ChargedLookahead::new(f, 8.0, 0.0));
        let mut on = Form::ALL.map(|f| ChargedLookahead::new(f, 8.0, 100.0));
        let mut seen = std::collections::HashSet::new();
        walk(|o| {
            let a = old.act(o);
            for p in &mut zero {
                assert_eq!(a, p.act(o));
            }
            let v: Vec<usize> = on.iter_mut().map(|p| p.act(o)).collect();
            for i in 0..4 {
                for j in 0..i {
                    if v[i] != v[j] {
                        seen.insert((i, j));
                    }
                }
            }
            a
        });
        assert_eq!(seen.len(), 6);
    }

    #[test]
    fn scales_equalize_the_mean_marginal_charge() {
        let target = Form::QuadraticProfile.mean_marginal(50);
        for f in Form::ALL {
            assert!((f.scale(50) * f.mean_marginal(50) - target).abs() < 1e-12);
        }
    }
}
