# Task 011 report: fees that deter arbitrage

2026-12-30. Rules only; no network was trained or run. Differences are alternative minus quadratic urgency in basis points of order notional, on the same 10,000 new paths (seeds 700,000-709,999). **Positive favours quadratic urgency.** Brackets are 95% paired path intervals, not adjusted for multiple comparisons.

## Result

**The claim, as fixed in advance, does not hold.** It required quadratic urgency to have the lower mean cost in all nine cells against each alternative.

- **Tuned TWAP: 9 of 9 cells.** Gains of 2.3 to 45.1.
- **Linear urgency: 7 of 9 cells.** At -0.5 and -1 all six cells favour quadratic urgency, by 5.0 to 10.8. At -2 it leads by 1.2 agent first, is unresolved under randomized order, and **loses by 1.0 agent last**.

So the advantage over linear urgency does not depend on the direction of the fee alone, but it disappears when deterrent fees respond strongly. In the paper's own direction it held in all 17 settings and three orderings.

## Primary comparison: mean implementation shortfall, eight actions, tuned in each cell

| Multiplier | Ordering | Quadratic | Linear | Tuned TWAP | Linear minus quadratic | TWAP minus quadratic |
|---|---|---|---|---|---|---|
| -0.5 | agent first | 110.3 | 118.0 | 113.8 | +7.7 [+7.1, +8.3] | +3.5 [+3.1, +3.9] |
| -0.5 | randomized | 113.9 | 121.6 | 117.4 | +7.7 [+7.2, +8.2] | +3.5 [+3.2, +3.9] |
| -0.5 | agent last | 116.7 | 123.3 | 122.5 | +6.6 [+6.2, +7.1] | +5.8 [+5.3, +6.2] |
| -1 | agent first | 129.7 | 134.7 | 133.5 | +5.0 [+4.8, +5.3] | +3.8 [+3.7, +3.9] |
| -1 | randomized | 134.3 | 142.7 | 138.4 | +8.5 [+8.2, +8.7] | +4.2 [+4.0, +4.3] |
| -1 | agent last | 143.0 | 153.9 | 145.3 | +10.8 [+10.6, +11.0] | +2.3 [+2.1, +2.4] |
| -2 | agent first | 147.9 | 149.1 | 193.1 | +1.2 [+1.1, +1.3] | +45.1 [+44.8, +45.5] |
| -2 | randomized | 216.2 | 216.3 | 249.1 | +0.1 [-0.1, +0.2] | +32.9 [+32.2, +33.6] |
| -2 | agent last | 274.5 | 273.5 | 283.6 | -1.0 [-1.1, -0.9] | +9.1 [+8.4, +9.8] |

## Tail cost, eight actions, tuned for J_0.25

| Multiplier | Ordering | Linear, J_0.25 | Linear, CVaR95 | TWAP, J_0.25 | TWAP, CVaR95 |
|---|---|---|---|---|---|
| -0.5 | agent first | +6.4 [+6.2, +6.7] | +3.7 [+3.0, +4.4] | +4.4 [+4.3, +4.5] | +6.6 [+6.2, +6.9] |
| -0.5 | randomized | +5.9 [+5.6, +6.2] | +1.6 [+0.9, +2.3] | +3.3 [+3.2, +3.4] | +4.1 [+3.7, +4.5] |
| -0.5 | agent last | +3.0 [+2.7, +3.3] | -1.9 [-2.7, -1.2] | +2.8 [+2.7, +3.0] | +0.1 [-0.3, +0.6] |
| -1 | agent first | +3.0 [+2.6, +3.4] | -18.5 [-19.3, -17.7] | +4.5 [+4.3, +4.6] | +6.0 [+5.5, +6.5] |
| -1 | randomized | +7.1 [+6.8, +7.4] | +3.7 [+2.8, +4.5] | +4.4 [+4.2, +4.6] | +5.2 [+4.6, +5.8] |
| -1 | agent last | +8.9 [+8.6, +9.2] | +1.3 [+0.5, +2.1] | +1.8 [+1.6, +1.9] | +0.1 [-0.5, +0.6] |
| -2 | agent first | -1.1 [-1.2, -1.0] | -6.9 [-7.2, -6.6] | +55.5 [+55.0, +55.9] | +87.4 [+86.3, +88.5] |
| -2 | randomized | -1.3 [-1.6, -1.1] | -5.6 [-6.1, -5.0] | +32.0 [+31.3, +32.7] | +29.3 [+27.9, +30.7] |
| -2 | agent last | -2.9 [-3.1, -2.7] | -8.3 [-8.8, -7.8] | +7.4 [+7.1, +7.7] | +23.2 [+22.4, +23.9] |

At -2, quadratic urgency also has the higher J_0.25 than linear urgency in all three orderings, although both were tuned for it. It has the higher CVaR95 than linear urgency in five of nine cells. Against TWAP it is lower in seven and unresolved in two.

## Free trade sizes

| Multiplier | Ordering | Equal slices, mean | Linear free, mean | Equal slices, CVaR95 (tuned for J) |
|---|---|---|---|---|
| -0.5 | agent first | +2.5 [+2.0, +2.9] | +1.3 [+0.6, +2.0] | +18.0 [+17.4, +18.6] |
| -0.5 | randomized | -0.1 [-0.2, +0.1] | +3.3 [+3.0, +3.5] | +14.3 [+13.7, +14.9] |
| -0.5 | agent last | -0.5 [-0.7, -0.2] | +6.5 [+6.0, +7.0] | +10.6 [+10.0, +11.2] |
| -1 | agent first | +0.6 [+0.4, +0.9] | -10.6 [-10.9, -10.4] | +14.5 [+13.6, +15.4] |
| -1 | randomized | +4.4 [+4.2, +4.6] | +3.6 [+3.3, +3.9] | +11.6 [+10.7, +12.6] |
| -1 | agent last | +0.1 [-0.0, +0.2] | +14.5 [+14.2, +14.8] | +10.7 [+10.1, +11.4] |
| -2 | agent first | -8.0 [-8.3, -7.7] | -17.1 [-17.2, -16.9] | +22.7 [+21.7, +23.7] |
| -2 | randomized | -17.6 [-18.3, -16.7] | -5.3 [-5.5, -5.1] | -15.5 [-17.1, -13.9] |
| -2 | agent last | -0.9 [-1.5, -0.2] | +0.2 [+0.1, +0.4] | +16.3 [+15.2, +17.4] |

On the mean, free-size quadratic urgency beats equal slices in three of nine cells, loses in four, and is unresolved in two. Its lower CVaR95 than equal slices, found in all 51 cells of Task 009, holds in **eight of nine** here.

Free-size linear urgency has the lower mean in three of nine cells, by 5.3 to 17.1. With both tuned for J_0.25, it has the lower CVaR95 in eight of nine.

## Baseline coefficients, not retuned

| Multiplier | Ordering | Linear minus quadratic | TWAP minus quadratic |
|---|---|---|---|
| -0.5 | agent first | +9.4 [+9.1, +9.7] | +4.0 [+3.7, +4.3] |
| -0.5 | randomized | +11.5 [+11.3, +11.7] | +3.7 [+3.4, +3.9] |
| -0.5 | agent last | +8.2 [+7.9, +8.4] | +7.0 [+6.6, +7.4] |
| -1 | agent first | +6.7 [+6.5, +7.0] | +2.4 [+2.1, +2.7] |
| -1 | randomized | +14.4 [+14.1, +14.7] | +1.5 [+1.2, +1.8] |
| -1 | agent last | +9.8 [+9.6, +10.0] | -5.6 [-6.0, -5.2] |
| -2 | agent first | -0.8 [-1.0, -0.5] | +6.1 [+5.6, +6.6] |
| -2 | randomized | -3.1 [-3.3, -2.9] | +6.1 [+5.6, +6.6] |
| -2 | agent last | +0.4 [+0.2, +0.6] | +5.6 [+5.0, +6.2] |

Coefficients tuned under the paper's fees do not carry over reliably: they lose two of nine cells to linear urgency and one to TWAP.

## Selected coefficients and sensitivity

| Multiplier | Ordering | chi, mean | chi, J | kappa, mean | kappa, J |
|---|---|---|---|---|---|
| -0.5 | agent first | 1546 | 5870 | 30.12 | 30.12 |
| -0.5 | randomized | 1870 | 5336 | 27.38 | 30.12 |
| -0.5 | agent last | 1405 | 5336 | 22.63 | 33.13 |
| -1 | agent first | 5870 | 5870 | 33.13 | 44.1 |
| -1 | randomized | 5336 | 5870 | 33.13 | 33.13 |
| -1 | agent last | 5336 | 5336 | 33.13 | 36.45 |
| -2 | agent first | 2.229e+04 | 3.59e+04 | 64.56 | 64.56 |
| -2 | randomized | 3.263e+04 | 3.59e+04 | 114.4 | 114.4 |
| -2 | agent last | 189.9 | 3.59e+04 | 1.726 | 114.4 |

- Mean cost rises with the size of the multiplier for every tuned eight-action policy.
- At baseline the mean-tuned chi is 1,381 to 2,209. At -1 it is 5,336 to 5,870. At -2 it is above 22,000 in two orderings and 190 in the third, where both urgency rules make only three to four purchases on average. In that cell much of the order is left to forced completion at the deadline: 55% on average for quadratic urgency, 37% for linear urgency, and 1% for tuned TWAP. In the other eight cells quadratic urgency leaves at most 3%. The lost comparison is therefore mostly between two rules that wait until the deadline. The relation in the paper for the size of chi was derived without responsive fees and was not tested here.
- Fees at -2 are strong: a 1% price gap moves the fee by about 100 bps before clipping. This cell is a stress test, not an estimate of any venue.

## Reported elsewhere

Cost components and free-size J_0.25 are in `results/analysis.json` and are not tabulated here. So are the frozen lookahead and the every-step TWAP; quadratic urgency tuned for the mean has the lower mean than both in all nine cells.

## Failures and incomplete cells

- No order failed to complete, and no cell is missing. Components add to the shortfall within 1e-8.
- In the -2 market the first tuning pass reached the top of the quadratic grids. The grids were extended once by twelve steps, as the protocol allows. Four selections, all for J_0.25, are still at the extended edge (eight actions in all three orderings; free sizes agent last), so those entries may understate what the rule can do. **No primary comparison is affected.**

## Departure from the protocol

The protocol says the selection is committed before evaluation. A failed file copy meant that commit did not happen, and the evaluation started anyway. The selection was written at 17:19:13, its hash was recorded at 17:19:47 when the evaluation started, and the first results were written at 17:20:19 (Taipei time). Afterwards the hash still matched, and rerunning the selection on the tuning files gave identical files. The selection and results were therefore committed together. Protocol and code were committed before any run (`7517edc`). The `REVISION_PLAN.md` that the protocol cites is a private planning note; the reading rule it fixed is stated in full in the protocol.

## Checks

Separate code recomputed 2,592 estimates and interval ends with a different interval method; none differed beyond its tolerance. It does not test the simulator itself. The simulator source is unchanged from the main branch.

## Files

`results/` holds tuning tables, selected policies, analysis, and hashes. The three episode files, with the tuning files and a provenance record, are in the Hugging Face dataset under `data/task011/`.

Checked again on 2026-12-30: recomputing the analysis from the archived episodes gave an identical `analysis.json`, and rerunning the evaluation from the committed coefficients on another build gave byte-identical episode files.
