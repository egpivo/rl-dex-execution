# Original research: provenance inventory

Checked 2026-12-29. Hashes are in [artifacts.lock.json](../../artifacts.lock.json).

## Verified here

| Item | Result |
|---|---|
| Source | `amm-lab@f37ee93` resolves and is the tip of `main`; the bridge builds with `--locked` |
| Six manifest checkpoints | All SHA-256 match `m3r_run_manifest.json`; all load |
| Development rows | 120 of 120 DQN rows (6 checkpoints x 20 seeds) and 60 of 60 lookahead rows match the committed CSVs to 4 decimals |
| Final-block means | Recomputed from the CSVs; they equal the paper's |
| arXiv | v1 only, posted 2026-07-12 |

## Reported in earlier project records

| Item | Record |
|---|---|
| 10 of 15 CSV hashes differ from the manifest only by line endings | research-kb PR #81 |
| Bounded replay of 400 development rows, all equal | research-kb PR #81 |
| Exact Python state that produced the results is **not recovered**; candidates `3a6518f`, `1a4555f`, `1eb1c79` | research-kb PR #81; accepted by the owner 2026-11-07 |
| E1 comparison with ETH/USDC data: realized volatility 0.60-0.72 against 0.5 in the simulator | research-kb PR #80 and #69; reviewed by language models, not by a human |
| Volatility and tail study: code written, nothing run | research-kb PR #81, amm-lab PR #8 |
| Historical replay contract: nine decisions open | research-kb #90 |

`f37ee93` is the public snapshot, not proof of the exact historical state.

## Missing or weaker than it looks

- **Reviewer reports.** Only a summary and an issue checklist exist (research-kb `DECISION.md`, #68). The full text was not found.
- **Code link.** `github.com/egpivo/amm-lab` returns 404 to the public. arXiv v1 cites it twice. KB records still call it public.
- **Five training-seed checkpoints** (11, 13, 17, 19, 23) exist but are not in the manifest. They were evaluated on development seeds, agent-first only.
- **Fee-aware TWAP** results do exist (`m3r_completion.csv`), contrary to a note in #68. Their cost equals plain TWAP in 2,000 of 2,000 rows, so it is a duplicate, not an extra baseline.
- **`Cargo.lock`** at the pinned commit (`d44ad532...`) differs from the one in the manifest (`05fc5d67...`). PR #81 reports the simulator-relevant packages are identical; matching replays support that.
- **Training logs** are only on Hugging Face (`egpivo/rl-execution-training-logs`).
