# Task 015: execution horizon and observed-form fee

Costs are in bps of order notional. Simulated prices. Nothing in the manuscript was changed.

## Results in brief

- **A. Horizon: the registered outcome is "not supported".** One of nine cells fails: at 15 steps with the agent first, the predicted coefficient costs 1.27 bps more than a retuned one, above the threshold of 1.0. The other eight are useful.
- The failing cell fails clearly: its interval is [1.20, 1.34].
- Descriptively, and under the protocol not as evidence for the relation: at 15 steps the predicted coefficient is 15.7 to 25.4 bps cheaper than the unchanged one. At 90 steps it is 1.21 cheaper agent-first, 0.35 more expensive with randomized ordering, and no different agent-last.
- Against simple proportional scaling it is cheaper in all three orderings at 15 steps (1.6 to 17.8 bps), and in three of six cells at 30 and 90 steps. Proportional scaling is 0.50 cheaper at 90 steps agent-first and no different in the other two.
- **B. Observed-form fee:** quadratic urgency is cheaper in eight of nine comparisons. Equal slices win in one, agent-last with free sizes, by 1.63 bps. All nine lie within 0.4 bps of the values expected in advance.

# A. Horizon

Extra cost means above the coefficient retuned at that horizon. Intervals: z = 3.220, 40,000 paired paths.

| H | Ordering | Predicted | Retuned | Unchanged | Predicted: extra cost | Label | Unchanged: extra cost | Power of the cell | Proportional: extra cost | Label |
|---:|---|---:|---:|---:|---|---|---|---|---|---|
| 15 | Agent-first | 1195 | 960 | 2263 | 1.27 [1.20, 1.34] | **materially wrong** | 26.30 [26.15, 26.44] | informative | 2.83 [2.74, 2.92] | materially wrong |
| 15 | Randomized | 934 | 960 | 2263 | 0.04 [−0.00, 0.08] | useful | 25.41 [25.25, 25.58] | informative | 3.64 [3.52, 3.76] | materially wrong |
| 15 | Agent-last | 1045 | 872 | 1700 | 0.42 [0.33, 0.50] | useful | 16.12 [16.00, 16.25] | informative | 18.24 [18.04, 18.44] | materially wrong |
| 30 | Agent-first | 1645 | 1546 | 2263 | 0.11 [0.05, 0.16] | useful | 1.98 [1.88, 2.08] | informative | 0.07 [−0.00, 0.14] | useful |
| 30 | Randomized | 1459 | 1405 | 2263 | 0.03 [−0.04, 0.10] | useful | 1.80 [1.66, 1.93] | informative | 0.01 [−0.05, 0.08] | useful |
| 30 | Agent-last | 1345 | 1405 | 1700 | −0.03 [−0.11, 0.04] | useful | 0.88 [0.78, 0.98] | flat | 1.97 [1.82, 2.12] | materially wrong |
| 90 | Agent-first | 3445 | 4009 | 2263 | 0.56 [0.42, 0.70] | useful | 1.77 [1.51, 2.02] | informative | 0.06 [0.01, 0.11] | useful |
| 90 | Randomized | 3559 | 2489 | 2263 | 0.37 [0.18, 0.56] | useful | 0.01 [−0.10, 0.13] | flat | 0.78 [0.54, 1.03] | undetermined |
| 90 | Agent-last | 2545 | 1700 | 1700 | −0.01 [−0.19, 0.17] | useful | 0.00 [0.00, 0.00] | flat | 0.55 [0.32, 0.78] | useful |

**Outcome: not supported.** Under the protocol, a single materially wrong cell decides. What may be said: *Eq. (13) with alpha and beta fixed at 50 steps fails to give a useful coefficient at 15 steps with the agent first.* No claim that the relation predicts useful coefficients across 15, 30 and 90 steps is allowed.

**Reported by cell**

- Predicted coefficient: useful in 8 of 9 cells, by 0.6 bps or less. It is cheaper than the unchanged one in 7, more expensive in 1 (90 steps, randomized, by 0.35), unresolved in 1.
- Six cells were informative: all three at 15 steps, two at 30, one at 90. In the other three (30 steps agent-last, 90 steps randomized and agent-last) the unchanged coefficient is itself within 1 bps, so they say little about the relation.
- Simple proportional scaling: useful in 4 cells, materially wrong in 4, undetermined in 1. The condition registered for separating the two is met at 15 steps, where Eq. (13) is cheaper by 1.6 to 17.8 bps. It was registered as an addition to a "supported" or "partly tested" outcome, so here it only describes those cells. The intervals of proportional minus predicted at the other horizons are outside the registered family and descriptive.
- The failing cell is not a question of noise: its interval is [1.20, 1.34]. The cost curve is steep there: on the tuning paths the neighbouring grid values 1161 and 1277 cost 0.90 and 2.25 bps extra.

**Shape of the cost curve, on the tuning paths** (multiples of the retuned coefficient)

| H | Ordering | Predicted / retuned | Within 0.5 bps | Within 1.0 bps | Bounded above / below | Predicted inside 0.5 / 1.0 |
|---:|---|---:|---|---|---|---|
| 15 | Agent-first | 1.25 | 0.91 to 1.10 | 0.83 to 1.21 | yes / yes | no / no |
| 15 | Randomized | 0.97 | 0.91 to 1.21 | 0.83 to 1.21 | yes / yes | yes / yes |
| 15 | Agent-last | 1.20 | 0.91 to 1.21 | 0.91 to 1.21 | yes / yes | yes / yes |
| 30 | Agent-first | 1.06 | 0.91 to 1.10 | 0.91 to 1.21 | yes / yes | yes / yes |
| 30 | Randomized | 1.04 | 1.00 to 1.21 | 0.91 to 1.33 | yes / yes | yes / yes |
| 30 | Agent-last | 0.96 | 0.91 to 1.10 | 0.83 to 1.21 | yes / yes | yes / yes |
| 90 | Agent-first | 0.86 | 1.00 to 1.10 | 0.75 to 1.21 | yes / yes | no / yes |
| 90 | Randomized | 1.43 | 0.75 to 1.46 | 0.62 to 1.61 | yes / yes | yes / yes |
| 90 | Agent-last | 1.50 | 0.83 to 1.61 | 0.75 to 1.77 | yes / yes | yes / yes |
| 50 | Agent-first | 0.99 | 1.00 to 1.10 | 0.75 to 1.21 | yes / yes | no / yes |
| 50 | Randomized | 0.95 | 0.68 to 1.10 | 0.56 to 1.21 | yes / yes | yes / yes |
| 50 | Agent-last | 1.13 | 0.83 to 1.33 | 0.75 to 1.46 | yes / yes | yes / yes |

All cells are bounded on both sides on the tuning paths, within a factor of two of the retuned value.

**Mean costs**

| H | Ordering | Predicted | Unchanged | Retuned | Proportional | Paper value | Unchanged minus predicted | Proportional minus predicted | Forced share, predicted |
|---:|---|---:|---:|---:|---:|---:|---|---|---:|
| 15 | Agent-first | 105.35 | 130.38 | 104.08 | 106.91 | 130.15 | 25.02 [24.90, 25.15] | 1.56 [1.45, 1.67] | 2.7% |
| 15 | Randomized | 107.08 | 132.45 | 107.04 | 110.68 | 132.27 | 25.38 [25.21, 25.54] | 3.60 [3.48, 3.72] | 3.7% |
| 15 | Agent-last | 119.71 | 135.41 | 119.29 | 137.53 | 123.77 | 15.70 [15.59, 15.82] | 17.82 [17.62, 18.03] | 3.0% |
| 30 | Agent-first | 93.21 | 95.08 | 93.10 | 93.17 | 94.87 | 1.87 [1.78, 1.96] | −0.04 [−0.12, 0.04] | 1.8% |
| 30 | Randomized | 98.25 | 100.02 | 98.22 | 98.23 | 99.89 | 1.77 [1.64, 1.89] | −0.02 [−0.09, 0.06] | 2.0% |
| 30 | Agent-last | 108.87 | 109.78 | 108.90 | 110.87 | 108.87 | 0.91 [0.80, 1.02] | 2.00 [1.86, 2.15] | 2.1% |
| 90 | Agent-first | 74.23 | 75.44 | 73.67 | 73.73 | 75.56 | 1.21 [1.01, 1.40] | −0.50 [−0.64, −0.36] | 0.8% |
| 90 | Randomized | 81.24 | 80.89 | 80.88 | 81.66 | 80.94 | −0.35 [−0.57, −0.14] | 0.41 [0.27, 0.56] | 0.7% |
| 90 | Agent-last | 91.51 | 91.53 | 91.53 | 92.08 | 92.02 | 0.01 [−0.17, 0.19] | 0.56 [0.43, 0.70] | 1.0% |
| 50 | Agent-first | 85.93 | 85.94 | 85.94 | 85.94 | 85.90 | 0.01 [−0.02, 0.04] | 0.01 [−0.02, 0.04] | 1.3% |
| 50 | Randomized | 92.14 | 91.93 | 91.93 | 91.93 | 91.83 | −0.21 [−0.33, −0.10] | −0.21 [−0.33, −0.10] | 1.2% |
| 50 | Agent-last | 102.53 | 102.50 | 102.39 | 102.50 | 102.56 | −0.04 [−0.10, 0.03] | −0.04 [−0.10, 0.03] | 1.5% |

Horizon 50 is a check and does not count toward the outcome.

**Also registered for reporting**

| H | Ordering | Share of unchanged's extra cost removed | Paper value: extra cost, 95% | Impact | Fees | Gas | Drift | Steps bought |
|---:|---|---:|---|---:|---:|---:|---:|---:|
| 15 | Agent-first | 95% | 26.06 [25.98, 26.15] | 58.20 | 40.40 | 6.79 | −0.03 | 13.8 |
| 15 | Randomized | 100% | 25.23 [25.13, 25.33] | 62.76 | 37.84 | 6.49 | −0.02 | 13.3 |
| 15 | Agent-last | 97% | 4.48 [4.41, 4.54] | 76.51 | 36.65 | 6.57 | −0.02 | 14.2 |
| 30 | Agent-first | 95% | 1.76 [1.70, 1.82] | 47.08 | 38.01 | 8.18 | −0.07 | 17.8 |
| 30 | Randomized | 98% | 1.67 [1.58, 1.75] | 54.63 | 35.62 | 8.07 | −0.07 | 17.7 |
| 30 | Agent-last | not informative | −0.03 [−0.07, −0.00] | 66.83 | 34.12 | 8.00 | −0.07 | 17.6 |
| 90 | Agent-first | 68% | 1.89 [1.73, 2.05] | 32.69 | 32.01 | 9.71 | −0.17 | 22.2 |
| 90 | Randomized | not informative | 0.06 [−0.01, 0.14] | 42.52 | 29.26 | 9.63 | −0.17 | 22.0 |
| 90 | Agent-last | not informative | 0.49 [0.42, 0.57] | 55.15 | 27.33 | 9.24 | −0.21 | 21.0 |
| 50 | Agent-first | not informative | −0.04 [−0.07, −0.01] | 41.28 | 35.87 | 8.94 | −0.16 | 20.0 |
| 50 | Randomized | not informative | −0.10 [−0.14, −0.06] | 49.91 | 33.42 | 8.97 | −0.16 | 20.3 |
| 50 | Agent-last | not informative | 0.17 [0.10, 0.23] | 62.42 | 31.66 | 8.63 | −0.17 | 19.4 |

Fees, impact, gas and drift add up to the mean cost. Steps bought: steps in which the rule itself bought, without the forced purchase. The cost of the two grid neighbours of every prediction, and whether the unchanged and proportional coefficients lie inside the bands, are in `results/A/analysis.json`; the range of predictions from one grid step in alpha and beta is in `predictions.json`.

# B. Observed-form fee specification

A form and three numbers from one week of one pool, not an empirical calibration. Intervals: z = 2.773, 10,000 paired paths.

| Comparison | Ordering | Advantage of quadratic urgency | Reading | Expected in advance |
|---|---|---|---|---:|
| Eight actions, against linear urgency | Agent-first | 8.83 [8.42, 9.23] | favours the rule | 8.8 |
| Eight actions, against linear urgency | Randomized | 7.04 [6.65, 7.43] | favours the rule | 7.2 |
| Eight actions, against linear urgency | Agent-last | 6.64 [6.23, 7.04] | favours the rule | 7.0 |
| Free sizes, against linear urgency | Agent-first | 3.25 [2.92, 3.58] | favours the rule | 3.1 |
| Free sizes, against linear urgency | Randomized | 2.42 [2.11, 2.73] | favours the rule | 2.5 |
| Free sizes, against linear urgency | Agent-last | 0.40 [0.12, 0.68] | favours the rule | 0.6 |
| Free sizes, against equal slices | Agent-first | 3.97 [3.80, 4.14] | favours the rule | 4.0 |
| Free sizes, against equal slices | Randomized | 1.91 [1.74, 2.09] | favours the rule | 1.8 |
| Free sizes, against equal slices | Agent-last | −1.63 [−1.83, −1.43] | favours the alternative | −1.6 |

| Ordering | Quadratic, eight | Linear, eight | Quadratic, free | Linear, free | Equal slices | Mean fee paid, quadratic eight | Steps at the cap, quadratic eight / free |
|---|---:|---:|---:|---:|---:|---:|---|
| Agent-first | 54.18 | 63.00 | 47.75 | 51.00 | 51.72 | 3.73 bps | 0.0% / 0.0% |
| Randomized | 58.27 | 65.31 | 49.97 | 52.39 | 51.88 | 3.82 bps | 1.3% / 0.0% |
| Agent-last | 65.28 | 71.91 | 53.49 | 53.89 | 51.86 | 3.90 bps | 2.6% / 0.2% |

The fee rarely moves far: the middle half of all steps lies between about 3.4 and 4.1 bps for the quadratic rules, and across all five policies the fee is at the cap in 0.0% to 3.5% of pool-steps. At most 0.06% of the quantity was bought at the cap. The on-chain figure of 2% is a share of swaps, so it is not directly comparable.

# Exploratory figure

![Advantage against fee response](results/fee_response.png)

*Exploratory, assembled after all values were known. Advantage of quadratic urgency in mean cost, eight actions, both sides tuned in each market; 95% pointwise bootstrap intervals. The two markers are two experiments on different simulated paths. Negative multiples mean fees that deter arbitrage. The multiple changes three coefficients together and fees are clipped, so the points are separate markets and not a dose-response curve. The point at 1 is the baseline market and the point at 0 a constant fee of 30 bps. Experiment 1 is Task 009 (tuning seeds from 640,000, evaluation from 660,000), Experiment 2 is Task 011 (690,000 and 700,000). Most intervals are smaller than the markers. The two registered panels are the rows, split by ordering. In Experiment 2 the selection was not committed before evaluation, because a file copy failed; its report documents this.*

# Record

| | |
|---|---|
| Protocols registered | commit a2d133f, before any code was committed or run |
| Simulator | commit a1b7a75, binary SHA-256 a5b033b7...; unchanged since |
| Selection committed | before the evaluation was started, in the private development repository (2026-12-31T12:18:25Z) |
| Evaluation started | A 2026-12-31T12:18:26Z, B 2026-12-31T12:19:17Z |
| Seeds | As registered |
| Hashes of binary, selection, policies, protocols and scripts | `results/A/environment.txt`, `results/B/environment.txt` |
| Hashes of raw files | `results/A/data.sha256`, `results/B/data.sha256` |
| Raw files | Hugging Face dataset, `data/task015/` |
| Verification | `verify.py`: 436 (A) and 66 (B) numbers and labels rebuilt, 0 differ |
| Status lines in the protocols | Frozen files, left as registered. The line "awaiting approval" in protocol B predates the approval recorded separately. "Before any code was written" in protocol A means before any code was committed or run; the history cannot show when it was written |

**Deviations and technical failures**

1. The first launch of the tuning of A stopped at once, before the grid was written, because the launch command did not pass the Python path. Nothing was simulated. It was restarted unchanged, with 18 threads instead of 9; thread count does not affect results.
2. No change of seeds, grids, coefficients, fee parameters, threshold or criteria. No optimum lay at the top of a grid. The evaluation was run once, and no result was read before both parts had finished.

# Assessment for the author

Advisory. The manuscript has not been changed.

| Question | Answer |
|---|---|
| Limitation reduced: one horizon only | Yes, for three more horizons in the same simulator. The rule was run and tuned at 15, 30 and 90 steps |
| Limitation reduced: Eq. (13) was read off results at 50 steps | Tested out of sample for the first time. The registered test failed, by one cell |
| Limitation reduced: fee form | Slightly. Under one observed form the pattern is that of a constant 5 bps, including the cases that equal slices win. Not a calibration |
| Still open | Other markets, sizes and price processes at other horizons; why the agent-first cell at 15 steps fails; comparisons with linear urgency, TWAP or networks at other horizons, which were not run |
| Are manuscript changes justified? | Yes, small ones |

Recommended for a next draft, if the author agrees:

1. State what was tested and the outcome in one sentence: Eq. (13), fixed at 50 steps, came within 0.6 bps of retuning in eight of nine cells and missed the registered limit of 1 bps in the ninth (1.27 bps, 15 steps, agent-first). Do not write that the relation is confirmed, or that it predicts good coefficients across horizons.
2. The more useful finding for a reader is that the coefficient has to be lowered for short horizons: kept at its 50-step value it costs 16 to 26 bps more than retuning at 15 steps and 0.9 to 2.0 at 30. At 90 steps it matters in one ordering only (1.8 bps).
   Eq. (13) could be offered as a *starting value for tuning*. **That reading was formed after the results and was not registered**; it would have to be labelled so, and its advantage over simple proportional scaling rests mainly on 15 steps.
3. One table by horizon and ordering in the appendix; one sentence on the observed-form fee, including the comparison that equal slices win.
4. The figure is optional. It adds no new number.

These results give no reason to change the journal target.

# Limits

One simulated market, one order size, three horizons. Intervals treat the tuned coefficients as given. All cells share seeds, so they are not nine independent tests. Model reviews are not human reviews.
