# Changelog

## 2026-12-30
- Task 009: TWAP with a tuned number of purchases, and one-step rules with free purchase sizes, in 17 markets (`research/task009/`); `ExecEnv::step_fracs`, `SlicedTwap`, `FreeLookahead`. No training.
- Task 008: quadratic-urgency rule against lookahead and TWAP in 17 market settings, including constant fees (`research/task008/`); driver option `--set`. No training.
- `research/task007/paper.py`: manuscript table rows and the order-size figure from the committed results.
- Task 007: completion-cost form of the rule, daily-volatility mixture, and order sizes from 0.5% to 10% (`research/task007/`). No training.

## 2026-12-29
- Task 006: frozen networks against the best one-step rule on 10,000 new paths (`research/task006/`). No training or tuning.
- Task 005: inventory-charge ablation (`research/task005a/`), volatility stress of frozen policies (`research/task005b/`), decision memo and proposed manuscript text (`research/task005/`). No training.
- Task 003: inventory-aware lookahead, variance proposition, and evaluation against the frozen networks on 10,000 further paths (`research/task003/`). No training.
- Task 002: ten retrained DQNs, evaluation on 10,000 fresh paths, cost, inventory and mean-tail diagnostics, and an inventory-risk design (`research/task002/`).
- Imported the original simulator, policies and training code from `amm-lab@f37ee93` (IMPORT.md).
- Added `research/revision-2026-12/`: numbers for the revised manuscript tables, from existing results.
- Repository bootstrap and baseline audit. No new methods, training or experiments.
