//! Per-episode cost split and per-step inventory records for frozen policies.
//!
//! Lookahead and TWAP run natively. A DQN is supplied as the action string its
//! greedy rollout produced (Python bridge), and is replayed here, so the
//! simulator itself is unchanged and the replay cross-checks the bridge.
//!
//! The forced final leg is separated by running the same actions under the
//! Standard completion rule: the two runs are identical up to that leg, so the
//! difference of each cost component is the forced leg's share.

use amm_lab::sim::env::{
    AgentOrder, CompletionRule, EnvConfig, EpisodeSummary, ExecEnv, MarketMode,
};
use amm_lab::sim::execution_agent::{ExecutionPolicy, LookaheadPolicy, TwapPolicy};
use clap::Parser;
use std::io::{BufWriter, Write};

#[derive(Parser)]
struct Args {
    /// CSV: policy,agent_order,seed,actions (one digit per step)
    #[arg(long)]
    actions: Option<String>,
    /// Run lookahead and TWAP natively on seeds [seed_base, seed_base + n_seeds)
    #[arg(long)]
    seed_base: Option<u64>,
    #[arg(long, default_value_t = 0)]
    n_seeds: u64,
    #[arg(long)]
    out_episodes: String,
    /// Little-endian f32, episodes in CSV order x 50 steps x 12 fields.
    #[arg(long)]
    out_steps: String,
}

const HORIZON: usize = 50;

fn order_of(s: &str) -> AgentOrder {
    match s {
        "before" => AgentOrder::Before,
        "random" => AgentOrder::Random,
        "after" => AgentOrder::After,
        _ => panic!("unknown order {s}"),
    }
}

fn config(seed: u64, order: AgentOrder, rule: CompletionRule) -> EnvConfig {
    let mut cfg = EnvConfig::baseline(MarketMode::DynamicDuopoly, seed);
    cfg.agent_order = order;
    cfg.completion_rule = rule;
    cfg
}

/// Returns the forced-terminal summary, the Standard-rule summary, the actions
/// taken and the 50 x 12 step record.
fn run(
    seed: u64,
    order: AgentOrder,
    mut act: impl FnMut(&amm_lab::sim::env::Observation, usize) -> usize,
) -> (EpisodeSummary, EpisodeSummary, String, Vec<f32>) {
    let mut env = ExecEnv::new(config(seed, order, CompletionRule::ForcedTerminal));
    let mut std_env = ExecEnv::new(config(seed, order, CompletionRule::Standard));
    let mut actions = String::new();
    let mut steps = Vec::with_capacity(HORIZON * 12);
    let mut t = 0;
    while !env.is_done() {
        let o = env.observe();
        let a = act(&o, t);
        actions.push(char::from(b'0' + a as u8));
        env.step(a);
        std_env.step(a);
        let (l, s) = (env.logs().last().unwrap(), std_env.logs().last().unwrap());
        let qty = l.agent_qty_a + l.agent_qty_b;
        let forced = qty - s.agent_qty_a - s.agent_qty_b;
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
                forced,
            ]
            .map(|x| x as f32),
        );
        t += 1;
    }
    (env.summary("ft"), std_env.summary("std"), actions, steps)
}

fn main() {
    let args = Args::parse();
    let mut ep = BufWriter::new(std::fs::File::create(&args.out_episodes).unwrap());
    let mut st = BufWriter::new(std::fs::File::create(&args.out_steps).unwrap());
    writeln!(
        ep,
        "policy,agent_order,seed,shortfall_bps,slippage_ex_fee_bps,fee_bps,gas_bps,drift_bps,\
         terminal_penalty_bps,forced_total_bps,forced_slippage_bps,forced_fee_bps,forced_gas_bps,\
         forced_drift_bps,forced_qty_frac,wait_share,completion_rate,actions"
    )
    .unwrap();
    let mut emit = |policy: &str,
                    order: &str,
                    seed: u64,
                    r: (EpisodeSummary, EpisodeSummary, String, Vec<f32>)| {
        let (f, s, actions, steps) = r;
        writeln!(
            ep,
            "{policy},{order},{seed},{:.9},{:.9},{:.9},{:.9},{:.9},{:.9},{:.9},{:.9},{:.9},{:.9},{:.9},{:.12},{},{:.9},{actions}",
            f.shortfall_bps,
            f.slippage_ex_fee_bps,
            f.fee_paid_bps,
            f.gas_paid_bps,
            f.drift_bps,
            f.terminal_penalty_bps,
            f.forced_terminal_cost_bps,
            f.slippage_ex_fee_bps - s.slippage_ex_fee_bps,
            f.fee_paid_bps - s.fee_paid_bps,
            f.gas_paid_bps - s.gas_paid_bps,
            f.drift_bps - s.drift_bps,
            f.completion_rate - s.completion_rate,
            f.wait_share,
            f.completion_rate,
        )
        .unwrap();
        for x in steps {
            st.write_all(&x.to_le_bytes()).unwrap();
        }
    };

    if let Some(base) = args.seed_base {
        for order in ["before", "random", "after"] {
            for (name, kappa) in [("lookahead_k16", 16.0), ("lookahead_k8", 8.0)] {
                for seed in base..base + args.n_seeds {
                    let mut p = LookaheadPolicy {
                        horizon: HORIZON,
                        kappa,
                        unfinished_penalty: 0.02,
                    };
                    emit(name, order, seed, run(seed, order_of(order), |o, _| p.act(o)));
                }
            }
            for seed in base..base + args.n_seeds {
                let mut p = TwapPolicy { horizon: HORIZON };
                emit("twap", order, seed, run(seed, order_of(order), |o, _| p.act(o)));
            }
        }
    }
    if let Some(path) = args.actions {
        let mut rd = csv::Reader::from_path(path).unwrap();
        for rec in rd.records() {
            let rec = rec.unwrap();
            let seed: u64 = rec[2].parse().unwrap();
            let acts = rec[3].as_bytes().to_vec();
            assert_eq!(acts.len(), HORIZON, "action string length");
            emit(
                &rec[0],
                &rec[1],
                seed,
                run(seed, order_of(&rec[1]), |_, t| (acts[t] - b'0') as usize),
            );
        }
    }
}
