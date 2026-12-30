# rl-dex-execution

Code and results for *Inventory-Based Execution and Reinforcement Learning in Automated Market Makers* by Wen-Ting Wang ([arXiv:2607.10960](https://arxiv.org/abs/2607.10960); version 1 was titled *Reinforcement Learning for Execution under Dynamic Fees in a Closed-Loop DEX Simulator*).

A trader buys a fixed quantity from two competing automated market makers with dynamic fees. The repository contains the closed-loop simulator (Rust), one-step execution rules, scheduled trading, a deep Q-network (PyTorch), and the protocols, tuned coefficients and results behind the paper.

The rule the paper proposes minimizes the cost of trading now plus `chi * (R'/Q)^2 / l`, where `R'/Q` is the share of the order left and `l` the number of steps left. It has one coefficient and needs no training. It is `QuadraticInverse` in [src/sim/charge_forms.rs](src/sim/charge_forms.rs).

**All results come from a simulated market.** They are not evidence of savings or profit in a live market.

## Build and test

Needs Rust 1.92 (edition 2024).

```bash
cargo build --release --locked --bins
cargo test --release --locked
```

## Reproduce the rules, without any network

This re-runs the committed rules on the recorded evaluation paths and compares every mean and CVaR95 with the committed results. It passes when no number differs by more than 0.05 bps; the paper reports tenths.

```bash
uv venv --python 3.10 .venv && uv pip install --python .venv/bin/python -r research/task002/requirements.txt
export PY=.venv/bin/python
JOBS=4 scripts/reproduce_rules.sh 008 out/008 base const_30   # two of 17 markets
JOBS=4 scripts/reproduce_rules.sh 009 out/009                 # every market except the baseline
```

The recorded runs used an ARM Mac. Checked on 2026-12-30: on another ARM Mac the output files are byte-identical; on x86-64 Linux they are not, and the largest difference in any mean or CVaR95 is 0.03 bps, in the two markets with slower arbitrage (below 0.01 bps elsewhere). All cells of both experiments take a few minutes on eight cores.

## Networks and data

Code is on GitHub; trained networks and data are on Hugging Face ([egpivo/rl-dex-execution](https://huggingface.co/datasets/egpivo/rl-dex-execution)), pinned by revision and hash in [artifacts.lock.json](artifacts.lock.json).

```bash
uv run --with huggingface_hub python scripts/fetch_artifacts.py   # about 280 MB into data/, every file checked
export FROZEN_DIR=data/rl_equilibrium                             # the original networks, for the run scripts
.venv/bin/python research/figures/make.py data/rl_equilibrium out/figs
```

The download holds all trained networks (with the saved intermediate ones), the original result files, the recorded actions of every network on every evaluation path, and the complete tuning and evaluation output for the reversed-fee experiment (Table A18, `data/task011/`). Data that cannot be redistributed comes with a script instead: see [research/raw-data](research/raw-data/README.md).

## What can be reproduced from this repository

| Part | Status |
|---|---|
| Simulator, rules, schedules, tuning grids | Yes |
| Rule results in the 17 markets | Yes, by the script above; the Task 009 baseline file also needs the networks |
| Tables and most figure data | From the committed `results/analysis.json` files |
| Evaluation of the trained networks | Yes, with the download. Checked on 1,920 paths over all 48 networks: actions and costs equal the recorded ones |
| Training new networks | The code runs, but regenerating the recorded networks bit for bit has not been tested |
| Exact retraining of the original networks | Not established; see [PROVENANCE.md](research/baseline-audit/PROVENANCE.md) |
| All figures | Yes, with the download |
| Daily volatilities and the on-chain fee note | Yes, after fetching the source data with the scripts in `research/raw-data`; the quotes are paid |
| The remaining comparison with reference data in the paper's appendix | No. That analysis code is not in this repository |

References to `amm-lab` and `research-kb` in the records are to the author's private repositories. They document where the work came from; reproducing the released experiments does not require access to them.

## Layout

| Path | Contents |
|---|---|
| [src/sim/](src/sim/), [src/bin/](src/bin/) | Simulator, rules, and command-line programs |
| [scripts/rl_equilibrium/](scripts/rl_equilibrium/README.md) | Original training and evaluation code |
| [research/](research/README.md) | One folder per experiment, with a map to the paper |
| [docs/architecture.md](docs/architecture.md) | State, actions, reward, timing, and training |
| [IMPORT.md](IMPORT.md) | Where the original code came from and how the copy was checked |
| [AGENTS.md](AGENTS.md) | Rules for contributors and the table of used seeds |

Protocols and selected coefficients were committed before each evaluation, except that for Task 011 only the hash of the coefficients was recorded beforehand; the reports name the commits. Commit ids in machine-written records are older ones; [docs/history-map.md](docs/history-map.md) translates them.

## Citation

```bibtex
@misc{wang2026inventory,
  author = {Wang, Wen-Ting},
  title  = {Inventory-Based Execution and Reinforcement Learning in Automated Market Makers},
  year   = {2026},
  eprint = {2607.10960},
  archivePrefix = {arXiv}
}
```

MIT license; see [LICENSE](LICENSE).
