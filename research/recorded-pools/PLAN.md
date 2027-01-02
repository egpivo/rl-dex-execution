# Plan for the test weeks

**Status: frozen on 2027-01-01 by the author's decision. No test week has been opened; that needs a second decision by the author.** Programs: `final/`. The locked copy of this plan is `final/PLAN.md`.

## Freeze (done)

1. Write the test script. Run it on the estimation weeks only; it must reproduce the published numbers.
2. An independent check of that script.
3. Commit together: [FREEZE_CANDIDATE.json](FREEZE_CANDIDATE.json), simulator, test script, this plan, and checksums of all of them (`final/FREEZE_SHA256SUMS`). A second list, `final/INPUTS_SHA256SUMS`, covers the events, trades, prices and states of the estimation weeks, and the code and job lists behind the coefficients.
4. The author decided to freeze. From now on none of these files changes. An error found later is reported, and results before and after the correction are both shown.

## Opening

The author decides separately. All weeks are then run once, with one report.

| Weeks from | Use |
|---|---|
| 2025-06-16, 10-13; 2026-01-12, 02-09, 04-20 | Main test |
| 2026-05-11, 05-25 | Extra, reported apart. They cannot rescue or sink the main result |

Slipstream's new contract started on 2026-04-03, so the week of 2026-04-20 uses it as well and gets immediate arbitrage. Fees and the threshold are read on chain for each week. Nothing is estimated on a test week.

## Main comparisons

Mean cost; rules tuned for the mean; estimated reaction; decision on the previous block; gas $0.02. Four cells: 25 and 100 bps, first and last.

1. **Linear minus quadratic.**
2. **Equal slices minus quadratic.**

Each cell is reported with its five weekly values, a 95% t interval on the weekly means (main) and an interval from resampling days (second). "Confirmed" is used for a comparison only if all four cells are positive and all four weekly intervals lie above zero. Otherwise each cell is described as it is.

**What to expect.** If weeks vary as they did before, the weekly interval is about ±0.7 to ±0.9 bps wide with five weeks. That should show the gain over linear urgency if it keeps its size, but one weak cell is enough to miss "confirmed". A miss is not evidence that there is no gain. It is enough for equal slices only in the case of 25 bps, first, and perhaps not there: the gain shrank over the estimation weeks and was gone in June 2026, and the test week of 2026-04-20 uses the same new contract.

**Changes from the protocol, made after seeing the estimation weeks.** The protocol gives both goals and all three reactions equal weight and asks for intervals from days. Here one goal and one reaction are the main ones, the rule decides on the previous block, and intervals from weeks come first because neighbouring days are related. The tail-tuned rules, which did worse, are still reported in full.

## Also reported, whatever it shows

- All three reactions, and the protocol's stability criterion: same sign in all three, and each difference larger than the absolute value of the mean error of Part A on the test weeks (the larger of the two pools, estimated reaction; both Slipstream contracts together, weighted by trades). That error may be very small, so the sign does most of the work. Applied to linear minus quadratic in the four cells, for each goal apart, gas $0.02; equal slices and TWAP are shown in the same way. It is evaluated twice, with the rule seeing the moment of its trade (as first designed) and with the previous block. "Stable" is used only if both pass. The failed verdict on the estimation weeks stays on record.
- The main comparisons without the week of 2026-04-20: four weeks, so descriptive only.
- CVaR95 and the rules tuned for mean and tail.
- Tuned TWAP; gas $0.20.
- The rules with an exchange price one block older, and with none.
- All these runs use the coefficients listed for them in the candidate file. Nothing is chosen again.
- λ = 0.75 with the frozen coefficients of the main run (previous block, $0.02, estimated reaction; both goals), marked exploratory. This is where the large order reversed.
- Part A as the protocol asks: error of the predicted second trade for each reaction and pool. "Estimated" means the model of [THRESHOLD_MODEL.md](../THRESHOLD_MODEL.md), as in Part B.
- Cost split; share of orders that move a pool by more than twice the target size or trade where under 5% of the recorded liquidity is left.
- Data quality for each week: swaps that the replay does not reproduce, and seconds without an exchange price. A week with such gaps is reported as it is, not dropped.

The two extra weeks get the main comparisons and the tail-tuned table only. Everything else is for the five main weeks.

## Not allowed

Choosing coefficients, weeks, thresholds or comparisons after opening; leaving out a week or a rule; training; changing the paper before the author has seen the report.
