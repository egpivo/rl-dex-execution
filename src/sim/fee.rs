//! Dynamic fee rules for competing pools.
//!
//! The linearized rule is *equilibrium-inspired*, not a solved equilibrium:
//! it is a first-order approximation of the dynamic-fee structure in
//! arXiv:2603.09669 (duopoly competition) and arXiv:2506.02869 (single-pool
//! two-regime behavior). Whether it actually behaves in the expected
//! two-regime way is a diagnostic, not an assumption.

use serde::{Deserialize, Serialize};

/// Inputs to a pool's fee rule at the start of a step.
#[derive(Debug, Clone, Copy)]
pub struct FeeInputs {
    /// Own pool inventory imbalance in [-1, 1] (positive = X-heavy).
    pub own_imbalance: f64,
    /// Rival pool inventory imbalance (0.0 in monopoly mode).
    pub rival_imbalance: f64,
    /// (own_mid - oracle) / oracle.
    pub oracle_misalignment: f64,
}

#[derive(Debug, Clone, Copy)]
pub struct FeePair {
    pub buy: f64,
    pub sell: f64,
}

pub trait FeeRule {
    fn name(&self) -> &'static str;
    fn fees(&self, inputs: &FeeInputs) -> FeePair;
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ConstantFee {
    pub fee: f64,
}

impl FeeRule for ConstantFee {
    fn name(&self) -> &'static str {
        "constant"
    }
    fn fees(&self, _inputs: &FeeInputs) -> FeePair {
        FeePair {
            buy: self.fee,
            sell: self.fee,
        }
    }
}

/// fee_buy  = base + a_own*own + a_rival*rival + a_oracle*misalignment
/// fee_sell = base - a_own*own - a_rival*rival - a_oracle*misalignment
/// both clipped to [min_fee, max_fee].
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LinearDynamicFee {
    pub base_fee: f64,
    pub a_own: f64,
    pub a_rival: f64,
    pub a_oracle: f64,
    pub min_fee: f64,
    pub max_fee: f64,
}

impl LinearDynamicFee {
    pub fn duopoly_default() -> Self {
        Self {
            base_fee: 0.003,
            a_own: 0.01,
            a_rival: -0.005,
            a_oracle: 0.5,
            min_fee: 0.0001,
            max_fee: 0.05,
        }
    }
}

impl FeeRule for LinearDynamicFee {
    fn name(&self) -> &'static str {
        "linear_dynamic"
    }
    fn fees(&self, inputs: &FeeInputs) -> FeePair {
        let tilt = self.a_own * inputs.own_imbalance
            + self.a_rival * inputs.rival_imbalance
            + self.a_oracle * inputs.oracle_misalignment;
        FeePair {
            buy: (self.base_fee + tilt).clamp(self.min_fee, self.max_fee),
            sell: (self.base_fee - tilt).clamp(self.min_fee, self.max_fee),
        }
    }
}

/// Fee of the observed form (Task 015 B): a minimum plus a slope times the
/// distance, in ticks, between the pool's price now and its average over the
/// last ten one-minute steps, capped. The same for buys and sells. In ppm.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct ObservedFormFee {
    pub min_ppm: f64,
    pub ppm_per_tick: f64,
    pub cap_ppm: f64,
}

/// One pool's ticks before the trades of the last ten steps, the current one
/// included. Steps before the start hold the starting tick.
#[derive(Debug, Clone)]
pub struct TickHistory(std::collections::VecDeque<f64>);

impl TickHistory {
    pub fn new(price: f64) -> Self {
        Self([Self::tick(price); 10].into())
    }
    fn tick(price: f64) -> f64 {
        price.ln() / 1.0001f64.ln()
    }
    pub fn push(&mut self, price: f64) {
        self.0.pop_front();
        self.0.push_back(Self::tick(price));
    }
    pub fn fee(&self, f: &ObservedFormFee) -> f64 {
        let d = (self.0[9] - self.0.iter().sum::<f64>() / 10.0).abs();
        (f.min_ppm + f.ppm_per_tick * d).min(f.cap_ppm) / 1e6
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Ticks 0, 20, 20, ... then a jump to 120 and back. Averages by hand.
    #[test]
    fn observed_form_by_hand() {
        let f = ObservedFormFee {
            min_ppm: 325.0,
            ppm_per_tick: 3.0,
            cap_ppm: 550.0,
        };
        let p = |tick: i32| 1000.0 * 1.0001f64.powi(tick);
        let mut h = TickHistory::new(p(0));
        let near = |h: &TickHistory, ppm: f64| assert!((h.fee(&f) * 1e6 - ppm).abs() < 1e-6);
        near(&h, 325.0);
        // the k-th step at 20: the average is 2k, the distance 20 - 2k
        for k in 1..=10 {
            h.push(p(20));
            near(&h, 325.0 + 3.0 * (20.0 - 2.0 * k as f64));
        }
        h.push(p(120)); // average 30, distance 90: 595 without the cap
        near(&h, 550.0);
        h.push(p(20)); // average 30, distance 10
        near(&h, 355.0);
        for _ in 0..8 {
            h.push(p(20));
            near(&h, 355.0);
        }
        h.push(p(20)); // the jump has left the window
        near(&h, 325.0);
        h.push(p(0)); // average 18, below it by 18: the sign does not matter
        near(&h, 379.0);
    }

    #[test]
    fn misalignment_tilts_fees_asymmetrically() {
        let rule = LinearDynamicFee::duopoly_default();
        // Pool mid above oracle: buying Y from the pool is expensive for
        // arbs anyway; selling Y to the pool is the arb direction, so the
        // rule should tilt buy/sell fees apart.
        let inp = FeeInputs {
            own_imbalance: 0.0,
            rival_imbalance: 0.0,
            oracle_misalignment: 0.01,
        };
        let f = rule.fees(&inp);
        assert!(f.buy > f.sell);
    }

    #[test]
    fn fees_are_clipped() {
        let rule = LinearDynamicFee::duopoly_default();
        let inp = FeeInputs {
            own_imbalance: 1.0,
            rival_imbalance: -1.0,
            oracle_misalignment: 1.0,
        };
        let f = rule.fees(&inp);
        assert!(f.buy <= rule.max_fee && f.sell >= rule.min_fee);
    }
}
