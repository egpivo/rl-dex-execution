//! Task 005 driver. Rules are FORM:kappa:eta (see `sim::charge_forms`), CL:alpha:chi
//! (see `sim::continuation`), SL:route:slices (`SlicedTwap`), FL:kappa:chi (`FreeLookahead`), AS|AZ:kappa:chi
//! (`SetLookahead` on the split or sizes action set), plus `twap`. Replayed policies
//! named split_* or sizes_* use that action set. Order size and gas can be changed (Task 007),
//! and so can the fee rule and arbitrage speed, with --set KEY=VALUE (Task 008).
//! --horizon changes the number of steps and --observed-fee MIN:SLOPE:CAP (ppm) the fee (Task 015).
//!   tune: ORDER:FORM:kappa:eta lines -> summary per candidate
//!   run:  NAME:ORDER:FORM:kappa:eta (or NAME:ORDER:twap) and/or replayed action
//!         strings -> the same episode and step records as exec_diagnostics,
//!         under an optional per-seed volatility file

use amm_lab::sim::action_sets::{ActionSet, SetLookahead};
use amm_lab::sim::charge_forms::{ChargedLookahead, Form};
use amm_lab::sim::continuation::ContinuationLookahead;
use amm_lab::sim::env::{
    AgentOrder, CompletionRule, EnvConfig, EpisodeSummary, ExecEnv, MarketMode, N_ACTIONS,
    Observation, action_spec,
};
use amm_lab::sim::execution_agent::{ExecutionPolicy, FreeLookahead, SlicedTwap, TwapPolicy};
use amm_lab::sim::fee::ObservedFormFee;
use clap::Parser;
use std::collections::HashMap;
use std::io::{BufRead, BufReader, BufWriter, Write};
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

#[derive(Parser)]
struct Args {
    /// tune | run
    mode: String,
    #[arg(long)]
    seed_base: u64,
    #[arg(long)]
    n_seeds: u64,
    /// File with one candidate (tune) or policy (run) per line
    #[arg(long)]
    rules: String,
    /// CSV policy,agent_order,seed,actions to replay (run)
    #[arg(long)]
    actions: Option<String>,
    /// CSV seed,sigma (annualized); default is the baseline 0.5
    #[arg(long)]
    sigmas: Option<String>,
    /// CSV seed,p0,...,p51: outside prices per episode instead of simulated ones (Task 014)
    #[arg(long, conflicts_with = "sigmas")]
    paths: Option<String>,
    #[arg(long)]
    out: String,
    #[arg(long)]
    out_steps: Option<String>,
    #[arg(long, default_value_t = 14)]
    threads: usize,
    /// Order size in Y (one pool holds 1000)
    #[arg(long, default_value_t = 50.0)]
    quantity: f64,
    /// Gas per pool touched, in X
    #[arg(long, default_value_t = 2.0)]
    gas: f64,
    /// Steps per order; replayed actions and price files need 50
    #[arg(long, default_value_t = 50)]
    horizon: usize,
    /// Fee of the observed form, MIN:SLOPE:CAP in ppm, ppm per tick, ppm
    #[arg(long, conflicts_with = "set")]
    observed_fee: Option<String>,
    /// Market parameter KEY=VALUE, repeatable; keys in `set`
    #[arg(long)]
    set: Vec<String>,
}

struct Market {
    sigma: Option<HashMap<u64, f64>>,
    paths: Option<HashMap<u64, Arc<Vec<f64>>>>,
    quantity: f64,
    gas: f64,
    horizon: usize,
    observed_fee: Option<ObservedFormFee>,
    set: Vec<(String, f64)>,
}

/// `constant` switches to constant-fee pools at that fee. `a_all` multiplies
/// the three dynamic-fee coefficients; `a_*` multiply one. `fees` multiplies
/// the base fee and the three coefficients together.
fn set(cfg: &mut EnvConfig, key: &str, v: f64) {
    let d = &mut cfg.dynamic_fee;
    match key {
        "constant" => {
            cfg.mode = MarketMode::ConstantDuopoly;
            cfg.constant_fee = v;
        }
        "a_own" => d.a_own *= v,
        "a_rival" => d.a_rival *= v,
        "a_oracle" => d.a_oracle *= v,
        "a_all" | "fees" => {
            d.a_own *= v;
            d.a_rival *= v;
            d.a_oracle *= v;
            if key == "fees" {
                d.base_fee *= v;
            }
        }
        "arb_speed" => cfg.arb.speed = v,
        _ => panic!("unknown market parameter {key}"),
    }
}

fn order_of(s: &str) -> AgentOrder {
    match s {
        "before" => AgentOrder::Before,
        "random" => AgentOrder::Random,
        "after" => AgentOrder::After,
        _ => panic!("unknown order {s}"),
    }
}

fn env(seed: u64, order: AgentOrder, rule: CompletionRule, sig: &Market) -> ExecEnv {
    let mut cfg = EnvConfig::baseline(MarketMode::DynamicDuopoly, seed);
    cfg.agent_order = order;
    cfg.completion_rule = rule;
    cfg.order.quantity = sig.quantity;
    cfg.agent_gas_cost = sig.gas;
    cfg.order.horizon = sig.horizon;
    cfg.observed_fee = sig.observed_fee;
    for (k, v) in &sig.set {
        set(&mut cfg, k, *v);
    }
    if let Some(m) = &sig.sigma {
        cfg.sigma = m[&seed];
    }
    if let Some(m) = &sig.paths {
        cfg.price_path = Some(m[&seed].clone());
    }
    ExecEnv::new(cfg)
}

fn lines(p: &str) -> Vec<String> {
    BufReader::new(std::fs::File::open(p).unwrap())
        .lines()
        .map(|l| l.unwrap().trim().to_string())
        .filter(|l| !l.is_empty())
        .collect()
}

fn rule(f: &[&str], horizon: usize) -> Box<dyn ExecutionPolicy> {
    if f[0] == "twap" {
        return Box::new(TwapPolicy { horizon });
    }
    if f[0] == "AS" || f[0] == "AZ" {
        return Box::new(SetLookahead {
            set: if f[0] == "AS" {
                ActionSet::Split
            } else {
                ActionSet::Sizes
            },
            horizon,
            kappa: f[1].parse().unwrap(),
            chi: f[2].parse().unwrap(),
        });
    }
    if f[0] == "FL" {
        return Box::new(FreeLookahead {
            horizon,
            kappa: f[1].parse().unwrap(),
            chi: f[2].parse().unwrap(),
        });
    }
    if f[0] == "SL" {
        return Box::new(SlicedTwap {
            horizon,
            slices: f[2].parse().unwrap(),
            route: f[1].parse().unwrap(),
        });
    }
    if f[0] == "CL" {
        return Box::new(ContinuationLookahead::new(
            horizon,
            f[1].parse().unwrap(),
            f[2].parse().unwrap(),
        ));
    }
    // LI, LW, QI, QW: their common scale is defined at 50 steps
    assert_eq!(horizon, 50, "{} needs 50 steps", f[0]);
    Box::new(ChargedLookahead::new(
        Form::parse(f[0]),
        f[1].parse().unwrap(),
        f[2].parse().unwrap(),
    ))
}

fn tune(a: &Args, sig: &Market) {
    let jobs = lines(&a.rules);
    let next = AtomicUsize::new(0);
    let mut rows: Vec<(usize, String)> = std::thread::scope(|s| {
        let hs: Vec<_> = (0..a.threads)
            .map(|_| {
                s.spawn(|| {
                    let mut out = Vec::new();
                    loop {
                        let j = next.fetch_add(1, Ordering::Relaxed);
                        let Some(job) = jobs.get(j) else { break };
                        let f: Vec<&str> = job.split(':').collect();
                        let order = order_of(f[0]);
                        let (mut x, mut fail, mut expo) = (Vec::new(), 0usize, 0.0);
                        for seed in a.seed_base..a.seed_base + a.n_seeds {
                            let mut e = env(seed, order, CompletionRule::ForcedTerminal, sig);
                            let mut p = rule(&f[1..], sig.horizon);
                            while !e.is_done() {
                                let w = p.fracs(&e.observe());
                                e.step_fracs(w);
                            }
                            expo += e
                                .logs()
                                .iter()
                                .map(|l| (l.remaining_after / sig.quantity).powi(2))
                                .sum::<f64>()
                                / sig.horizon as f64;
                            let m = e.summary("r");
                            if !m.shortfall_bps.is_finite()
                                || (m.completion_rate - 1.0).abs() > 1e-9
                            {
                                fail += 1;
                            }
                            x.push(m.shortfall_bps);
                        }
                        let n = x.len() as f64;
                        let mean = x.iter().sum::<f64>() / n;
                        x.sort_by(|p, q| q.total_cmp(p));
                        let c = (n * 0.05).round() as usize;
                        let cvar = x[..c].iter().sum::<f64>() / c as f64;
                        out.push((
                            j,
                            format!("{},{mean:.9},{cvar:.9},{:.9},{fail}", f.join(","), expo / n),
                        ));
                    }
                    out
                })
            })
            .collect();
        hs.into_iter().flat_map(|h| h.join().unwrap()).collect()
    });
    rows.sort_by_key(|r| r.0);
    let mut f = BufWriter::new(std::fs::File::create(&a.out).unwrap());
    writeln!(
        f,
        "agent_order,form,kappa,eta,mean,cvar95,mean_sq_remaining,failed_paths"
    )
    .unwrap();
    for (_, r) in rows {
        writeln!(f, "{r}").unwrap();
    }
}

fn episode(
    seed: u64,
    order: AgentOrder,
    sig: &Market,
    mut act: impl FnMut(&Observation, usize) -> [f64; 2],
) -> (EpisodeSummary, EpisodeSummary, String, Vec<f32>) {
    let mut e = env(seed, order, CompletionRule::ForcedTerminal, sig);
    let mut s = env(seed, order, CompletionRule::Standard, sig);
    let (mut acts, mut steps, mut t) = (String::new(), Vec::with_capacity(600), 0);
    while !e.is_done() {
        let o = e.observe();
        let a = act(&o, t);
        // 'x' marks a purchase outside the action set
        acts.push(
            (0..N_ACTIONS)
                .find(|&i| action_spec(i).1 == a)
                .map_or('x', |i| char::from(b'0' + i as u8)),
        );
        e.step_fracs(a);
        s.step_fracs(a);
        let (l, m) = (e.logs().last().unwrap(), s.logs().last().unwrap());
        steps.extend(
            [
                o.oracle_price,
                o.remaining_inventory,
                l.agent_qty_a,
                l.agent_qty_b,
                l.agent_cash_flow_x,
                l.agent_fee_paid_x,
                l.agent_gas_x,
                o.pool_a_fee_buy,
                o.pool_b_fee_buy,
                o.pool_a_oracle_gap_bps,
                o.pool_b_oracle_gap_bps,
                l.agent_qty_a + l.agent_qty_b - m.agent_qty_a - m.agent_qty_b,
            ]
            .map(|x| x as f32),
        );
        t += 1;
    }
    (e.summary("ft"), s.summary("std"), acts, steps)
}

fn run(a: &Args, sig: &Market) {
    let mut ep = BufWriter::new(std::fs::File::create(&a.out).unwrap());
    let mut st = a
        .out_steps
        .as_ref()
        .map(|p| BufWriter::new(std::fs::File::create(p).unwrap()));
    writeln!(
        ep,
        "policy,agent_order,seed,shortfall_bps,slippage_ex_fee_bps,fee_bps,gas_bps,drift_bps,terminal_penalty_bps,forced_total_bps,forced_qty_frac,completion_rate,actions"
    )
    .unwrap();
    let mut emit = |name: &str,
                    order: &str,
                    seed: u64,
                    r: (EpisodeSummary, EpisodeSummary, String, Vec<f32>)| {
        let (f, s, acts, steps) = r;
        writeln!(
            ep,
            "{name},{order},{seed},{:.9},{:.9},{:.9},{:.9},{:.9},{:.9},{:.9},{:.12},{:.9},{acts}",
            f.shortfall_bps,
            f.slippage_ex_fee_bps,
            f.fee_paid_bps,
            f.gas_paid_bps,
            f.drift_bps,
            f.terminal_penalty_bps,
            f.forced_terminal_cost_bps,
            f.completion_rate - s.completion_rate,
            f.completion_rate
        )
        .unwrap();
        if let Some(st) = &mut st {
            for x in steps {
                st.write_all(&x.to_le_bytes()).unwrap();
            }
        }
    };
    if let Some(p) = &a.actions {
        for l in lines(p).iter().skip(1) {
            let f: Vec<&str> = l.split(',').collect();
            let seed = f[2].parse().unwrap();
            let b = f[3].as_bytes();
            assert_eq!(b.len(), 50);
            let set = match f[0].split('_').next().unwrap() {
                n @ ("split" | "sizes") => ActionSet::parse(n),
                _ => ActionSet::Original,
            };
            let r = episode(seed, order_of(f[1]), sig, |o, t| {
                set.fracs((b[t] - b'0') as usize, o)
            });
            emit(f[0], f[1], seed, r);
        }
    }
    for l in lines(&a.rules) {
        let f: Vec<&str> = l.split(':').collect();
        for seed in a.seed_base..a.seed_base + a.n_seeds {
            let mut p = rule(&f[2..], sig.horizon);
            emit(
                f[0],
                f[1],
                seed,
                episode(seed, order_of(f[1]), sig, |o, _| p.fracs(o)),
            );
        }
    }
}

fn main() {
    let a = Args::parse();
    let sigma = a.sigmas.as_ref().map(|p| {
        lines(p)
            .iter()
            .skip(1)
            .map(|l| {
                let f: Vec<&str> = l.split(',').collect();
                (f[0].parse().unwrap(), f[1].parse().unwrap())
            })
            .collect()
    });
    let paths = a.paths.as_ref().map(|p| {
        lines(p)
            .iter()
            .skip(1)
            .map(|l| {
                let (s, r) = l.split_once(',').unwrap();
                let v = r.split(',').map(|x| x.parse().unwrap()).collect();
                (s.parse().unwrap(), Arc::new(v))
            })
            .collect()
    });
    let sig = Market {
        sigma,
        paths,
        quantity: a.quantity,
        gas: a.gas,
        horizon: a.horizon,
        observed_fee: a.observed_fee.as_ref().map(|x| {
            let v: Vec<f64> = x.split(':').map(|y| y.parse().unwrap()).collect();
            let [min_ppm, ppm_per_tick, cap_ppm] = v[..] else {
                panic!("MIN:SLOPE:CAP")
            };
            ObservedFormFee {
                min_ppm,
                ppm_per_tick,
                cap_ppm,
            }
        }),
        set: a
            .set
            .iter()
            .map(|x| {
                let (k, v) = x.split_once('=').expect("KEY=VALUE");
                (k.to_string(), v.parse().unwrap())
            })
            .collect(),
    };
    match a.mode.as_str() {
        "tune" => tune(&a, &sig),
        "run" => run(&a, &sig),
        m => panic!("unknown mode {m}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rule(f: &[&str]) -> Box<dyn ExecutionPolicy> {
        super::rule(f, 50)
    }

    /// Slope zero is the constant-fee market. Otherwise the fees in the records
    /// are those of the definition, from the pool prices before each step.
    #[test]
    fn observed_form_fee_in_the_market() {
        let fee = |a, b, c| {
            let mut m = market(None);
            m.observed_fee = Some(ObservedFormFee {
                min_ppm: a,
                ppm_per_tick: b,
                cap_ppm: c,
            });
            m
        };
        let (mut low, mut cap) = (0, 0);
        for seed in 30_000..30_020u64 {
            for order in [AgentOrder::Before, AgentOrder::Random, AgentOrder::After] {
                for r in RULES {
                    let go = |m: &Market| {
                        let mut p = rule(r);
                        episode(seed, order, m, |o, _| p.fracs(o))
                    };
                    let (a, b) = (
                        go(&fee(500.0, 0.0, 550.0)),
                        go(&with(&[("constant", 0.0005)])),
                    );
                    assert_eq!((a.0.shortfall_bps, a.2, a.3), (b.0.shortfall_bps, b.2, b.3));
                }
                let m = fee(325.0, 3.0, 550.0);
                let mut e = env(seed, order, CompletionRule::ForcedTerminal, &m);
                let mut p = rule(&["FL", "0", "2000"]);
                let mut k: Vec<[f64; 2]> = Vec::new();
                while !e.is_done() {
                    let o = e.observe();
                    k.push([o.pool_a_mid, o.pool_b_mid].map(|x| x.ln() / 1.0001f64.ln()));
                    let t = k.len() - 1;
                    for (i, f) in [(0, o.pool_a_fee_buy), (1, o.pool_b_fee_buy)] {
                        let mean = (0..10).map(|j| k[t.saturating_sub(j)][i]).sum::<f64>() / 10.0;
                        let want = (325.0 + 3.0 * (k[t][i] - mean).abs()).min(550.0);
                        assert!((f * 1e6 - want).abs() < 1e-6);
                        low += (want < 400.0) as i32;
                        cap += (want == 550.0) as i32;
                    }
                    assert_eq!(
                        (o.pool_a_fee_buy, o.pool_b_fee_buy),
                        (o.pool_a_fee_sell, o.pool_b_fee_sell)
                    );
                    let w = p.fracs(&o);
                    e.step_fracs(w);
                }
            }
        }
        assert!(low > 0 && cap > 0);
    }

    fn market(sigma: Option<HashMap<u64, f64>>) -> Market {
        Market {
            sigma,
            paths: None,
            quantity: 50.0,
            gas: 2.0,
            horizon: 50,
            observed_fee: None,
            set: vec![],
        }
    }

    fn with(set: &[(&str, f64)]) -> Market {
        let mut m = market(None);
        m.set = set.iter().map(|(k, v)| (k.to_string(), *v)).collect();
        m
    }

    fn on_path(seed: u64, p: Vec<f64>) -> Market {
        let mut m = market(None);
        m.paths = Some(HashMap::from([(seed, Arc::new(p))]));
        m
    }

    const RULES: [&[&str]; 5] = [
        &["CL", "0", "2209"],
        &["LI", "16", "0"],
        &["SL", "G", "20"],
        &["FL", "0", "3000"],
        &["SL", "O", "20"],
    ];

    /// The simulated prices, supplied as a path, give the stored results exactly.
    #[test]
    fn supplied_gaussian_path_changes_nothing() {
        for seed in 30_000..30_020u64 {
            let c = EnvConfig::baseline(MarketMode::DynamicDuopoly, seed);
            let g = amm_lab::sim::oracle::gbm_path(51, c.s0, c.mu, c.sigma, c.dt, seed);
            for order in [AgentOrder::Before, AgentOrder::Random, AgentOrder::After] {
                for r in RULES {
                    let go = |m: &Market| {
                        let mut p = rule(r);
                        episode(seed, order, m, |o, _| p.fracs(o))
                    };
                    let (a, b) = (go(&market(None)), go(&on_path(seed, g.clone())));
                    assert_eq!((a.0.shortfall_bps, a.2, a.3), (b.0.shortfall_bps, b.2, b.3));
                }
            }
        }
    }

    /// Paths that agree up to step k give the same observations and purchases up to k.
    #[test]
    fn future_prices_are_not_observed() {
        for seed in 30_000..30_010u64 {
            let c = EnvConfig::baseline(MarketMode::DynamicDuopoly, seed);
            let g = amm_lab::sim::oracle::gbm_path(51, c.s0, c.mu, c.sigma, c.dt, seed);
            for k in [0usize, 10, 30, 49] {
                let h: Vec<f64> = g
                    .iter()
                    .enumerate()
                    .map(|(i, x)| if i > k { x * 1.05 } else { *x })
                    .collect();
                for order in [AgentOrder::Before, AgentOrder::Random, AgentOrder::After] {
                    for r in RULES {
                        let go = |p: &Vec<f64>| {
                            let (mut q, mut seen) = (rule(r), Vec::new());
                            episode(seed, order, &on_path(seed, p.clone()), |o, _| {
                                let a = q.fracs(o);
                                seen.push((o.to_vec(), a));
                                a
                            });
                            seen
                        };
                        let (a, b) = (go(&g), go(&h));
                        assert_eq!(a[..=k], b[..=k]);
                        assert!(k == 49 || a[k + 1].0 != b[k + 1].0);
                    }
                }
            }
        }
    }

    /// Only relative prices matter: the level of the input is rescaled away.
    #[test]
    fn price_level_is_rescaled() {
        let p: Vec<f64> = (0..52).map(|i| 1.0 + 0.001 * (i % 7) as f64).collect();
        let q: Vec<f64> = p.iter().map(|x| x * 2048.0).collect();
        let go = |v: Vec<f64>| {
            let mut r = rule(RULES[0]);
            episode(1, AgentOrder::After, &on_path(1, v), |o, _| r.fracs(o))
        };
        assert_eq!(go(p).0.shortfall_bps, go(q).0.shortfall_bps);
    }

    /// 50 slices on the action set is the paper's TWAP; equal slices are equal,
    /// are counted right and complete the order without a forced purchase.
    #[test]
    fn sliced_twap() {
        let m = market(None);
        for seed in 30_000..30_020u64 {
            let go = |r: &[&str]| {
                let mut p = rule(r);
                episode(seed, AgentOrder::After, &m, |o, _| p.fracs(o))
            };
            let (a, b) = (go(&["twap"]), go(&["SL", "G", "50"]));
            assert_eq!((a.0.shortfall_bps, a.2), (b.0.shortfall_bps, b.2));
            for n in [1usize, 3, 7, 25, 50] {
                for route in ["P", "S", "C", "O"] {
                    let r = go(&["SL", route, &n.to_string()]);
                    let q: Vec<f32> = r.3.chunks(12).map(|s| s[2] + s[3]).collect();
                    let t: Vec<usize> = (0..50).filter(|&i| q[i] > 0.0).collect();
                    assert_eq!(t, (0..n).map(|k| k * 50 / n).collect::<Vec<_>>());
                    assert!(t.iter().all(|&i| (q[i] - 50.0 / n as f32).abs() < 1e-3));
                    assert!((r.1.completion_rate - 1.0).abs() < 1e-9);
                }
            }
        }
    }

    /// Free-size rules complete the order, buy in steps of 1%, and at a high
    /// charge buy everything at once.
    #[test]
    fn free_lookahead() {
        let m = market(None);
        for seed in 30_000..30_020u64 {
            let go = |r: &[&str]| {
                let mut p = rule(r);
                episode(seed, AgentOrder::After, &m, |o, _| p.fracs(o))
            };
            let bought = |r: &[&str]| -> Vec<f32> {
                let e = go(r);
                assert!((e.1.completion_rate - 1.0).abs() < 1e-9);
                e.3.chunks(12).map(|s| s[2] + s[3]).collect()
            };
            assert!((bought(&["FL", "0", "1e7"])[0] - 50.0).abs() < 1e-3);
            let q = bought(&["FL", "0", "1000"]);
            assert!(
                q[..49]
                    .iter()
                    .all(|x| (x / 0.5 - (x / 0.5).round()).abs() < 1e-3)
            );
            assert!(q.iter().filter(|x| **x > 0.0).count() > 3);
        }
    }

    /// Dynamic fees with zero coefficients are the constant-fee market, and
    /// multiplying by one changes nothing.
    #[test]
    fn market_parameters_nest() {
        let run = |m: &Market, seed| {
            let mut p = rule(&["CL", "0", "2209"]);
            episode(seed, AgentOrder::After, m, |o, _| p.fracs(o))
        };
        let mut differs = false;
        for seed in 30_000..30_040u64 {
            let (z, c) = (
                run(&with(&[("a_all", 0.0)]), seed),
                run(&with(&[("constant", 0.003)]), seed),
            );
            assert_eq!((z.0.shortfall_bps, &z.2), (c.0.shortfall_bps, &c.2));
            let b = run(&market(None), seed);
            let one = run(
                &with(&[("fees", 1.0), ("a_own", 1.0), ("arb_speed", 1.0)]),
                seed,
            );
            assert_eq!((b.0.shortfall_bps, &b.2), (one.0.shortfall_bps, &one.2));
            differs |= b.0.shortfall_bps != c.0.shortfall_bps;
        }
        assert!(differs);
    }

    /// With the same shocks, the first observation is identical whatever sigma
    /// is: nothing the policy sees reveals the episode's volatility in advance.
    #[test]
    fn sigma_is_not_observed_in_advance() {
        for seed in 30_000..30_020u64 {
            let obs = |s: f64| {
                let m = market(Some(HashMap::from([(seed, s)])));
                let e = env(seed, AgentOrder::After, CompletionRule::ForcedTerminal, &m);
                e.observe().to_vec()
            };
            assert_eq!(obs(0.5), obs(0.68));
            assert_eq!(obs(0.5), obs(3.4));
        }
    }

    #[test]
    fn baseline_sigma_file_changes_nothing_and_scenarios_share_shocks() {
        for seed in 30_000..30_020u64 {
            let path = |m: &Market| {
                let mut e = env(seed, AgentOrder::After, CompletionRule::ForcedTerminal, m);
                while !e.is_done() {
                    e.step(1);
                }
                e.logs().iter().map(|l| l.oracle_price).collect::<Vec<_>>()
            };
            let at = |s: f64| path(&market(Some(HashMap::from([(seed, s)]))));
            assert_eq!(path(&market(None)), at(0.5));
            let dt = 1.0 / 525_600.0f64;
            let z = |p: &[f64], s: f64| -> Vec<f64> {
                p.windows(2)
                    .map(|w| ((w[1] / w[0]).ln() + 0.5 * s * s * dt) / (s * dt.sqrt()))
                    .collect()
            };
            for (u, v) in z(&at(0.5), 0.5).iter().zip(z(&at(1.0), 1.0)) {
                assert!((u - v).abs() < 1e-8);
            }
        }
    }
}
