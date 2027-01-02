# Execution record of the test weeks

`PLAN.md` and `FREEZE_CANDIDATE.json` say that no test week has been opened. That was true when they were frozen, and they are kept unchanged. **The test weeks were opened later the same day, once, after a second authorization by the author.** This page records what happened.

Times are on 2027-01-01, UTC+8. They come from the commits of the author's private research repository and from file times on the machines that ran the test.

| Time | Event | Source |
|---|---|---|
| 20:08 | Programs, coefficients, recovery model, plan, and hashes frozen | commit `6a97f15844528bf1757e179af9b125aa4b1a1425` |
| 20:37 | Second authorization recorded | commit `40a5522bd22395a30b46bf4904e59d3383115c6f` |
| 20:38 | Data steps started on the seven weeks | file times |
| 21:11 to 21:14 | Check of the recorded trades stopped for 4 of 14 pool-weeks (see below) | logs, file times |
| 21:16 | Data steps complete | log, file times |
| 21:21 | Cost simulation (512 configurations of 2,352 orders) and report, run once | log, file times |
| 21:25 | Results recorded | commit `152c0906b944273292ec0d09a8f5a95aeccb8260` |

## Authorization

The author's decision, as recorded before the run:

> I authorize opening all seven test weeks exactly once under the frozen Part B protocol at commit 6a97f158. Proceed with the complete locked evaluation.

"Part B" is the working name of this experiment. Its conditions included: no change of coefficients, comparisons, or criteria; no estimation on test weeks; no week, setting, or rule left out; the two extra weeks kept apart. Before the run, all 23 frozen files matched their hashes, and so did the 82 input files of the tuning weeks.

## Weeks

| Use | Weeks from |
|---|---|
| Main test | 2025-06-16, 2025-10-13, 2026-01-12, 2026-02-09, 2026-04-20 |
| Extra, reported apart | 2026-05-11, 2026-05-25 |

All seven were run and reported.

## Interruption

Four of the 14 checks of recorded trades (both pools, weeks of 2026-05-11 and 2026-05-25) stopped because the data machine ran out of memory. No cost had been computed. The output was kept, the same frozen program was run again for those four, one at a time, and the last two copy steps of `data.sh` were done by hand. All swaps of the seven weeks, 3,277,497, were then reproduced.

## Results

- **Against linear urgency:** the criterion is met. Quadratic urgency costs 1.1 to 2.1 bps less, in all four cases and every week.
- **Against equal slices:** not met. Cheaper in one case, dearer in one, unclear in two.
- **Stability criterion of the original protocol:** not met.

Tables: [README.md](README.md). Full report: [results/report_test.txt](results/report_test.txt).

## Verification

- **Result file.** `res_test.bin` has the SHA-256 `366e11efaa8ff41408adeac03e92d21f9a3d5b19d050e1acb9d892d9311b69b4`, both in the original output and in the published dataset.
- **Second computation.** [recheck.py](recheck.py), written separately from `evaluate.py`, gives the same means, intervals, weekly values, and tails from that file ([results/recheck.txt](results/recheck.txt)). It does not check the simulator.
- **Simulator.** An independent AI model reviewed it on the tuning weeks before the freeze, with a simulator of its own. No person has reviewed it.
- **Programs.** All 23 frozen files are available here with their original hashes: 16 in this folder and seven in [frozen-run/](frozen-run/README.md).

## What cannot be checked from here

- The private commits and file times. These files were first published after the test, so the public history does not prove the order of freeze, authorization, and run.
- A new run from the raw data. Pool events and exchange prices are not redistributed, and `INPUTS_SHA256SUMS` covers the tuning weeks only.
- The exact software. The versions of Python and its packages and the compiled simulator were not recorded with the run, so an exact repetition is not claimed.
