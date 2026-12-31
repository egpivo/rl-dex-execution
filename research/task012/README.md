# Table A19: linear against quadratic urgency with free sizes, reversed fees

**Post hoc.** This comparison was chosen after the Task 011 results were known. It is descriptive and concerns reversed fees only. It uses the archived Task 011 paths: no new policy, tuning or evaluation block.

## What is compared

| | |
|---|---|
| Markets | All three fee coefficients multiplied by -0.5, -1 or -2 (`neg_half`, `neg_one`, `neg_double`), everything else at baseline |
| Orderings | Agent first (F), randomized (R), last (L); nine cells in all |
| Policies | `flinre_*` and `fquadre_*` of [Task 011](../task011/PROTOCOL.md): linear and quadratic urgency with free purchase sizes, tuned in the cell |
| Objectives | `_mean`: mean cost. `_J`: J_0.25 = 0.75 mean + 0.25 CVaR95 |
| Coefficients | [`policies_*.txt`](../task011/results/) and [`selection.json`](../task011/results/selection.json) of Task 011 |
| Seeds | Tuning 690,000-699,999; evaluation 700,000-709,999 |
| Difference | Linear minus quadratic on the same paths, in bps; positive favors quadratic urgency |

## Counts over the nine cells

| Column | Point estimate: quadratic / linear lower | 95% interval: quadratic / linear / unresolved | Corrected for nine cells: quadratic / linear / unresolved |
|---|---|---|---|
| Tuned for the mean: mean | 6 / 3 | 6 / 3 / 0 | 5 / 3 / 1 |
| Tuned for J_0.25: mean | 4 / 5 | 4 / 5 / 0 | 4 / 5 / 0 |
| Tuned for J_0.25: CVaR95 | 1 / 8 | 1 / 8 / 0 | 1 / 8 / 0 |

Table A19 prints the point estimates with the corrected intervals. One cell per column is borderline after the correction:

| Column | Cell | Difference | Corrected interval |
|---|---|---|---|
| Tuned for the mean: mean | -2, L | +0.236 | [-0.007, +0.478], includes zero |
| Tuned for J_0.25: mean | -0.5, F | -0.372 | [-0.743, -0.002] |
| Tuned for J_0.25: CVaR95 | -1, R | -1.515 | [-2.959, -0.013] |

The last two exclude zero by so little that another bootstrap seed or another interval method can change the reading.

## Intervals

10,000 paired paths; tuned coefficients taken as given. The correction is Bonferroni over the nine cells of one column, not over the three columns. For the mean: normal intervals from the paired standard error (2.7729 standard errors when corrected). For CVaR95: percentile bootstrap over paths, 4,000 draws, seed 20261239, with CVaR95 recomputed in each draw. The Task 011 report uses a different bootstrap seed, so its 95% intervals differ slightly.

## Reproduce

After `scripts/fetch_artifacts.py`, from the repository root:

```bash
$PY research/task012/table_a19.py data/task011 out/table_a19.json      # checks the input hashes, prints the table
$PY research/task012/verify_a19.py data/task011 out/table_a19.json     # second route, own interval methods
JOBS=2 scripts/reproduce_rules.sh 011 out/011                          # optional: simulate the evaluation paths again
```

The last command also rebuilds the files behind Table A18. `table_a19.py out/011 ...` then works without the download, on a machine where the files come out byte-identical.

## What was re-run

Checked on 2026-12-31 on an ARM Mac. This covers the free-size policies of Table A19 only; it is not a reproduction of the whole study.

| Step | Seeds | Compared with | Result |
|---|---|---|---|
| Tuning of both free-size rules, three markets, three orderings | 690,000-699,999 | Free-size rows of the archived `tune_*.csv` and `tuneext_*.csv` | 1,287 of 1,287 rows identical as text, in the same order; no tolerance |
| Selection, from the archived tuning files | none | `selection.json`, `policies_*.txt` | Files identical |
| Evaluation of all 26 policies, nine cells | 700,000-709,999 | SHA-256 of the archived episode files | Three of three identical |
| Table A19 and its check | none | Task 011 analysis; second route | 380 comparisons, none differs: point estimates to 1e-6 bps, the mean's intervals to 2e-4 bps, bootstrap interval ends to 0.35 standard errors plus 0.01 bps, average CVaR95 interval width to 5%, readings and counts exactly |

Tuning costs are stored to nine decimals in bps. **Not re-run:** tuning of the eight-action rules, of tuned TWAP and of equal slices, which Table A18 uses.

## Limits

- The selected coefficients were not committed before the Task 011 evaluation; only their hash was recorded when it started ([report](../task011/REPORT.md)).
- For J_0.25 at multiplier -2, agent last, the quadratic coefficient is at the top of its extended grid.
- Neither rule leaves anything to the forced purchase in these cells.
