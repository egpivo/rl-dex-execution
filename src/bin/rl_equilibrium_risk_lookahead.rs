//! Task 003 driver for the inventory-risk-adjusted lookahead.
//!   tune:    every (kappa, eta) in the grid, every ordering, on a seed block
//!   act:     action strings for frozen parameters (replayed by exec_diagnostics)
//!   reparam: how often some eta = 0 rule reproduces a frozen rule's actions

use amm_lab::sim::env::{AgentOrder, CompletionRule, EnvConfig, ExecEnv, MarketMode};
use amm_lab::sim::execution_agent::ExecutionPolicy;
use amm_lab::sim::risk_lookahead::RiskAwareLookahead;
use clap::Parser;
use std::io::{BufWriter, Write};
use std::sync::atomic::{AtomicUsize, Ordering};

#[derive(Parser)]
struct Args {
    /// tune | act | reparam
    mode: String,
    #[arg(long)]
    seed_base: u64,
    #[arg(long)]
    n_seeds: u64,
    #[arg(long, value_delimiter = ',', default_value = "")]
    kappas: Vec<String>,
    #[arg(long, value_delimiter = ',', default_value = "")]
    etas: Vec<String>,
    /// name:order:kappa:eta (repeatable)
    #[arg(long)]
    policy: Vec<String>,
    #[arg(long)]
    out: String,
    #[arg(long, default_value_t = 16)]
    threads: usize,
}

const ORDERS: [(&str, AgentOrder); 3] = [
    ("before", AgentOrder::Before),
    ("random", AgentOrder::Random),
    ("after", AgentOrder::After),
];

fn rule(kappa: f64, eta: f64) -> RiskAwareLookahead {
    RiskAwareLookahead {
        horizon: 50,
        kappa,
        eta,
        unfinished_penalty: 0.02,
    }
}

fn env(seed: u64, order: AgentOrder) -> ExecEnv {
    let mut cfg = EnvConfig::baseline(MarketMode::DynamicDuopoly, seed);
    cfg.agent_order = order;
    cfg.completion_rule = CompletionRule::ForcedTerminal;
    ExecEnv::new(cfg)
}

fn nums(v: &[String]) -> Vec<f64> {
    v.iter().map(|x| x.parse().expect("number")).collect()
}

fn parse(p: &str) -> (String, usize, f64, f64) {
    let f: Vec<&str> = p.split(':').collect();
    let o = ORDERS.iter().position(|x| x.0 == f[1]).expect("order");
    (f[0].into(), o, f[2].parse().unwrap(), f[3].parse().unwrap())
}

fn tune(a: &Args) {
    let mut jobs = Vec::new();
    for o in 0..3 {
        for &k in &nums(&a.kappas) {
            for &e in &nums(&a.etas) {
                jobs.push((o, k, e));
            }
        }
    }
    let next = AtomicUsize::new(0);
    let mut rows: Vec<(usize, String)> = std::thread::scope(|s| {
        let hs: Vec<_> = (0..a.threads)
            .map(|_| {
                s.spawn(|| {
                    let mut out = Vec::new();
                    loop {
                        let j = next.fetch_add(1, Ordering::Relaxed);
                        let Some(&(o, k, e)) = jobs.get(j) else { break };
                        let (mut x, mut fail, mut expo) = (Vec::new(), 0usize, 0.0);
                        for seed in a.seed_base..a.seed_base + a.n_seeds {
                            let mut en = env(seed, ORDERS[o].1);
                            let mut p = rule(k, e);
                            while !en.is_done() {
                                let act = p.act(&en.observe());
                                en.step(act);
                            }
                            expo += en
                                .logs()
                                .iter()
                                .map(|l| (l.remaining_after / 50.0).powi(2))
                                .sum::<f64>()
                                / 50.0;
                            let sm = en.summary("r");
                            if !sm.shortfall_bps.is_finite()
                                || (sm.completion_rate - 1.0).abs() > 1e-9
                            {
                                fail += 1;
                            }
                            x.push(sm.shortfall_bps);
                        }
                        let n = x.len() as f64;
                        let mean = x.iter().sum::<f64>() / n;
                        let sd =
                            (x.iter().map(|v| (v - mean).powi(2)).sum::<f64>() / (n - 1.0)).sqrt();
                        x.sort_by(|p, q| q.total_cmp(p));
                        let c = (n * 0.05).round() as usize;
                        let cvar = x[..c].iter().sum::<f64>() / c as f64;
                        out.push((
                            j,
                            format!(
                                "{},{k},{e},{mean:.9},{sd:.9},{cvar:.9},{:.9},{fail}",
                                ORDERS[o].0,
                                expo / n
                            ),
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
        "agent_order,kappa,eta,mean,sd,cvar95,mean_sq_remaining,failed_paths"
    )
    .unwrap();
    for (_, r) in rows {
        writeln!(f, "{r}").unwrap();
    }
}

fn act(a: &Args) {
    let mut f = BufWriter::new(std::fs::File::create(&a.out).unwrap());
    writeln!(f, "policy,agent_order,seed,actions").unwrap();
    for p in &a.policy {
        let (name, o, k, e) = parse(p);
        for seed in a.seed_base..a.seed_base + a.n_seeds {
            let mut en = env(seed, ORDERS[o].1);
            let mut r = rule(k, e);
            let mut s = String::new();
            while !en.is_done() {
                let x = r.act(&en.observe());
                s.push(char::from(b'0' + x as u8));
                en.step(x);
            }
            writeln!(f, "{name},{},{seed},{s}", ORDERS[o].0).unwrap();
        }
    }
}

/// On states visited by a frozen rule, share of decisions reproduced by each
/// eta = 0 rule on a fine kappa grid, over all decisions and over those with
/// more than 0.5% of the order left.
fn reparam(a: &Args) {
    let mut f = BufWriter::new(std::fs::File::create(&a.out).unwrap());
    writeln!(
        f,
        "policy,agent_order,kappa_alt,agree_all,agree_material,paths_identical"
    )
    .unwrap();
    let ks: Vec<f64> = (0..=200).map(|i| i as f64 * 0.5).collect();
    for p in &a.policy {
        let (name, o, k, e) = parse(p);
        let (mut n, mut nm) = (0u64, 0u64);
        let (mut g, mut gm, mut same) = (
            vec![0u64; ks.len()],
            vec![0u64; ks.len()],
            vec![0u64; ks.len()],
        );
        for seed in a.seed_base..a.seed_base + a.n_seeds {
            let mut en = env(seed, ORDERS[o].1);
            let mut r = rule(k, e);
            let mut ok = vec![true; ks.len()];
            while !en.is_done() {
                let ob = en.observe();
                let x = r.act(&ob);
                let mat = ob.remaining_frac > 0.005;
                n += 1;
                nm += mat as u64;
                for (i, &q) in ks.iter().enumerate() {
                    let hit = rule(q, 0.0).act(&ob) == x;
                    g[i] += hit as u64;
                    gm[i] += (hit && mat) as u64;
                    ok[i] &= hit;
                }
                en.step(x);
            }
            for i in 0..ks.len() {
                same[i] += ok[i] as u64;
            }
        }
        for i in 0..ks.len() {
            writeln!(
                f,
                "{name},{},{},{:.6},{:.6},{:.6}",
                ORDERS[o].0,
                ks[i],
                g[i] as f64 / n as f64,
                gm[i] as f64 / nm as f64,
                same[i] as f64 / a.n_seeds as f64
            )
            .unwrap();
        }
    }
}

fn main() {
    let a = Args::parse();
    match a.mode.as_str() {
        "tune" => tune(&a),
        "act" => act(&a),
        "reparam" => reparam(&a),
        m => panic!("unknown mode {m}"),
    }
}
