# Rules for contributors and coding agents

- The original research is immutable. The files listed in [IMPORT.md](IMPORT.md) define the published baseline: new behaviour goes in new modules, or behind defaults that reproduce it exactly.
- New models carry a distinct version identifier. The published DQN stays the baseline.
- Never overwrite an output. Every new result records code commit, configuration, seeds, checkpoint hash and environment.
- Write the protocol and commit it, with any tuned coefficient, before running the evaluation paths. Use a seed block that no table below lists.
- Pin exact commits and hashes; never "latest".
- Do not merge or train without the maintainer's approval.

## Seeds

Every block below has been inspected, unless marked reserved, and cannot confirm anything new.

| Block | Use |
|---|---|
| 20,000-20,199 | Validation and tuning of the original system |
| 30,000-30,499, 40,000-49,999 | Development |
| 90,000-90,999 | Original final block |
| 500,000-509,999 | Task 002 evaluation |
| 510,000-519,999 / 520,000-529,999 | Task 003 tuning / evaluation |
| 540,000-549,999 / 550,000-559,999 | Task 005A tuning / evaluation |
| 560,000-569,999 | Task 006 evaluation |
| 600,000-609,999 | Task 005B evaluation |
| 610,000-619,999 | Task 007 evaluation, daily volatilities |
| 620,000-629,999 / 630,000-639,999 | Task 007 tuning / evaluation, order size |
| 640,000-649,999 | Tasks 008, 009 and 010 tuning |
| 650,000-659,999, 660,000-669,999, 670,000-679,999 | Tasks 008, 009, 010 evaluation |
| 680,000-681,999 | Task 010 checkpoint check |
| 690,000-699,999 / 700,000-709,999 | Task 011 tuning / evaluation, reversed fees |
| 720,000-729,999 / 800,000-839,999 | Task 015 A tuning / evaluation, horizons |
| 740,000-749,999 / 750,000-759,999 | Task 015 B tuning / evaluation, observed-form fee |
| 1,000,000-1,011,999 | Training paths; 1,000,000-1,008,771 also Task 014 tuning |
| 1,100,000-1,116,752 | Task 014 evaluation, historical prices |
| 150,000-150,199, 170,000-170,199, 190,000-190,999, 200,000-357,999; training from 10,000,000 | **Reserved** for an unrun volatility study. Do not use |

## Evidence labels

- **Verified:** checked against the pinned artifact in this repository.
- **Reported:** taken from the paper or a project record, not re-checked.
- **Post hoc:** computed after the outcomes were known. Descriptive, never confirmatory.
- **Missing:** not found.

Simulator results are not evidence of live-market performance or profit.
