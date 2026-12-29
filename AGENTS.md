# Rules

- The original research is immutable. Never write into `.baseline/` data or change `amm-lab` artifacts. The code listed in [IMPORT.md](IMPORT.md) defines the published baseline: new behaviour goes in new modules or behind defaults that reproduce it exactly.
- Without separate owner authorization: no training, no new experiments, no data purchases, no manuscript edits, no merges.
- New models carry a distinct version identifier. The published DQN stays the baseline.
- Never overwrite an output. Every new result records code commit, config, seeds, checkpoint hash and environment.
- Pin exact commits and hashes; never "latest".
- Issue research-kb #90 (historical path replay) has its own contract. Do not execute or change it from here.

## Seeds

| Block | Use |
|---|---|
| 20,000-20,199 | Validation and tuning |
| 30,000-30,499, 40,000-40,499 | Development; already visible |
| 90,000-90,999 | Original final block. **Already inspected**: not valid for confirming anything new |
| 500,000-509,999 | Task 002 evaluation (`research/task002/`). **Now inspected** |
| 150,000-150,199, 170,000-170,199, 190,000-190,999, 200,000-357,999; training from 10,000,000 | Reserved by the volatility and tail study (amm-lab PR #8). Do not use |

## Evidence policy

Label every statement about a result:

- **Verified:** checked against the pinned artifact in this repo.
- **Reported:** taken from the paper or a project record, not re-checked.
- **Post hoc:** computed after the outcomes were known. Descriptive, never confirmatory.
- **Missing:** not found.

Simulator results are not evidence of live-market performance or profit.
