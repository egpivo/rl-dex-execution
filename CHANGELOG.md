# Changelog

## 1.0.0 (2027-01-02): code for version 3 of the paper
- New title and README.
- Task 014: historical outside prices (`research/task014/`). Task 015: other horizons and a fee of the observed form (`research/task015/`). Recorded pools on Base (`research/recorded-pools/`). Per-path output on Hugging Face under `data/task014/`, `data/task015/` and `data/recorded-pools/`.
- Simulator: options for the horizon, outside prices from a file, and an observed-form fee. Defaults give the earlier results.
- Machine names and local paths were replaced; no number, seed, selection or result changed.

## 2026-12-31
- Table A19: linear against quadratic urgency with free sizes under reversed fees, from the archived Task 011 paths (`research/task012/`). `scripts/reproduce_rules.sh` now also covers Task 011. No new policy, tuning or evaluation block.

## 2026-12-30
- Task 011: rules under reversed fee coefficients (`research/task011/`), with the full output on Hugging Face under `data/task011/`; new pin in `artifacts.lock.json`. No training and no change to the simulator.
- Networks and data move to Hugging Face: `scripts/fetch_artifacts.py` and a pin in `artifacts.lock.json`. `research/raw-data/`: scripts that fetch the paid quotes and the on-chain swaps. Removed the daily variances derived from the paid quotes; their hash and summary stay.
- Prepared the repository for release: new README and `research/README.md`, `scripts/reproduce_rules.sh`, shorter AGENTS.md. Removed internal planning notes and PROJECT.md. Machine names and local paths in older notes and manifests were replaced by hardware descriptions; no number, seed, hash or selection changed.
- Task 010: 30 networks trained on action sets with small and split purchases (`research/task010/`), paired intervals, and all manuscript figures in one script (`research/figures/make.py`).
- Task 009: TWAP with a tuned number of purchases, and one-step rules with free purchase sizes, in 17 markets (`research/task009/`); `ExecEnv::step_fracs`, `SlicedTwap`, `FreeLookahead`. No training.
- Task 008: quadratic-urgency rule against lookahead and TWAP in 17 market settings, including constant fees (`research/task008/`); driver option `--set`. No training.
- `research/task007/paper.py`: manuscript table rows and the order-size figure from the committed results.
- Task 007: completion-cost form of the rule, daily-volatility mixture, and order sizes from 0.5% to 10% (`research/task007/`). No training.

## 2026-12-29
- Task 006: frozen networks against the best one-step rule on 10,000 new paths (`research/task006/`). No training or tuning.
- Task 005: inventory-charge ablation (`research/task005a/`), volatility stress of frozen policies (`research/task005b/`), and an on-chain fee note (`research/task005/`). No training.
- Task 003: inventory-aware lookahead, variance proposition, and evaluation against the frozen networks on 10,000 further paths (`research/task003/`). No training.
- Task 002: ten retrained DQNs, evaluation on 10,000 fresh paths, cost, inventory and mean-tail diagnostics, and an inventory-risk design (`research/task002/`).
- Imported the original simulator, policies and training code from `amm-lab@f37ee93` (IMPORT.md).
- Added `research/revision-2026-12/`: numbers for the revised manuscript tables, from existing results.
- Repository bootstrap and baseline audit. No new methods, training or experiments.
