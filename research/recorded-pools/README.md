# Rules on recorded pools

Quadratic urgency, linear urgency, equal slices and tuned TWAP on the recorded history of two WETH/USDC pools on Base: Uniswap v3 (`0xd0b53D92...F224`) and Aerodrome Slipstream (`0xb2cc224c...DC59`). Section 5.4 and Appendix B of the paper.

Swaps and liquidity changes are replayed; the outside price comes from Binance. No order was sent. The recovery of the pools from our own trades is a model, estimated on the tuning weeks.

**The test weeks were opened once, on 2027-01-01, after the freeze and a second authorization: see [EXECUTION_RECORD.md](EXECUTION_RECORD.md).** `PLAN.md` and `FREEZE_CANDIDATE.json` show the state before that and are kept unchanged.

## Result

Mean cost of the alternative minus that of quadratic urgency, in bps, with 95% t intervals from five weekly means. Rules tuned for the mean.

| Order, place in block | Linear urgency | Equal slices | Tuned TWAP |
|---|---|---|---|
| 25 bps, first | +1.06 [0.56, 1.56] | +1.32 [0.04, 2.60] | +2.32 [0.77, 3.87] |
| 25 bps, last | +1.33 [0.54, 2.12] | +0.33 [-0.57, 1.23] | +1.43 [0.32, 2.55] |
| 100 bps, first | +1.78 [0.30, 3.26] | +0.24 [-0.61, 1.09] | +3.21 [1.67, 4.75] |
| 100 bps, last | +2.05 [0.61, 3.50] | -0.67 [-1.24, -0.11] | +2.54 [1.40, 3.67] |

The criterion fixed before the test weeks were opened is met against linear urgency and not against equal slices. The stability criterion of the original protocol (same sign with no, immediate and estimated recovery) is not met. It had already failed on the tuning weeks; the main setting, the mean as the main tuning objective, and the present criterion were chosen after that.

Outside prices from the test weeks had already been used in the experiment with historical prices (`research/task014`), so the two experiments are not wholly independent. The pool events of these weeks had not been used in this study before this test. Full output: [results/report_test.txt](results/report_test.txt).

## Files

| File | Use |
|---|---|
| `EXECUTION_RECORD.md` | Freeze, authorization, run, and checks, in order |
| `PLAN.md` | Plan fixed before the test weeks were opened |
| `frozen-run/` | Original versions of the seven programs that were changed for publication |
| `FREEZE_CANDIDATE.json`, `PARTA_FREEZE.json` | Coefficients and recovery model |
| `week_params.py`, `extract.py`, `export.py`, `trades.py`, `replay.py` | Data steps (`data.sh`) |
| `prep.py`, `sim/`, `jobs.py`, `evaluate.py` | Pool states, simulator, report (`run.sh`) |
| `recheck.py` | Second computation of the main numbers, from the result file alone |
| `ticks.py`, `verify_est.py` | Checks |

`FREEZE_SHA256SUMS` lists the files as they were when the test was run. Sixteen are in this folder unchanged, among them the coefficients, the simulator and the evaluation. The other seven were changed here so that they run elsewhere (`data.sh`, `run.sh`, `weeks.py`, `extract.py`, `export.py`, `trades.py`, `replay.py`); the originals and the differences are in [frozen-run/](frozen-run/README.md). `PLAN.md` mentions working notes that are not in this repository.

## Run

Set `RLDEX_DATA` to a folder with

- `pool_events/event=Swap|Mint|Burn/**/*.parquet`: all events of the two pools since their creation, with columns `pool_address`, `event_name`, `block_number`, `log_index`, `transaction_hash`, `decoded_json`;
- `klines_1s/ETHUSDT/` and `klines_1s/USDCUSDT/`: monthly files of one-second candles from `data.binance.vision`.

Then, in this folder, `bash data.sh est python3` and `bash run.sh est python3`. Needs `numpy`, `duckdb`, `pyarrow` and Rust. Fee settings are read on chain from public endpoints. Neither input is redistributed, and there is no script here that fetches the liquidity events.
