# rl-dex-execution

Research code for the next stage of *Reinforcement Learning for Execution under Dynamic Fees in a Closed-Loop DEX Simulator* ([arXiv:2607.10960](https://arxiv.org/abs/2607.10960)).

**State:** the original simulator, policies and training code, plus a baseline audit. There are no new methods or models yet.

| Read | For |
|---|---|
| [IMPORT.md](IMPORT.md) | Where the code came from and how the copy was checked |
| [scripts/rl_equilibrium/README.md](scripts/rl_equilibrium/README.md) | Running, training and evaluating the original system |
| [PROJECT.md](PROJECT.md) | Scope, status, decisions waiting for the owner |
| [AGENTS.md](AGENTS.md) | Rules, including the evidence policy |
| [docs/architecture.md](docs/architecture.md) | State, actions, reward, inference and training of the original system |
| [research/baseline-audit/PROVENANCE.md](research/baseline-audit/PROVENANCE.md) | What the original evidence is and how far it is verified |
| [research/baseline-audit/REPORT.md](research/baseline-audit/REPORT.md) | Inference, accounting and counterfactual feasibility; risk findings |
| [research/opportunities.md](research/opportunities.md) | Tracks A, B, C with effort and compute |
| [research/quantpedia-2027.md](research/quantpedia-2027.md) | Gap assessment for the Quantpedia Awards 2027 |
| [artifacts.lock.json](artifacts.lock.json) | Pinned commits and hashes |

## Build

```bash
cargo build --release --locked --bins
cargo test --release --locked
```

## Reproduce the audit

Needs Rust 1.92, `uv`, and read access to `egpivo/amm-lab` (private on 2026-12-29).

```bash
AMM_LAB=/path/to/amm-lab scripts/fetch_baseline.sh      # extracts the pinned commit into .baseline/
uv venv --python 3.10 .venv && uv pip install --python .venv/bin/python torch==2.5.1 numpy==1.26.4
.venv/bin/python research/baseline-audit/probe.py              # 520 episodes on development seeds
.venv/bin/python research/baseline-audit/describe_committed.py # statistics from the original CSVs
.venv/bin/python research/revision-2026-12/make_tables.py      # numbers for the revised manuscript tables
```
