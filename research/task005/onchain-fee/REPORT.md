# A real dynamic fee, observed on chain (descriptive)

**Use in the paper: yes, as one calibration paragraph.** Data already held on `wtwang-wsl` show a live ETH/USDC pool whose fee responds to price deviation. It supports the idea of a price-responsive fee. It also shows that the simulator's fee is far higher and reacts far more strongly than this pool's.

Source: Swap events of Aerodrome Slipstream WETH/USDC on Base (`0xb2cc224c...dc59`) in the lake `amm/uniswap_v3_fragmentation/base/raw/pool_events`. Script: `fee_rule.py`. Numbers: `results.json`.

## Method

When active liquidity is the same after two consecutive swaps, the price move gives the input net of fee, so fee = 1 - net input / paid input. **Control:** on the Uniswap pool with a fixed 500 ppm fee, the 1st to 99th percentiles are 500.0 ppm in all six weeks.

Deviation = distance in ticks (about 1 bp each) between the price before the swap and its 10-minute time-weighted average.

## Result (six separate weeks, no selection on the fee)

| Week from | Swaps | Usable | Median fee | 1st to 99th percentile | Intercept, ppm | Slope, ppm per tick | R2 | Within 5 ppm |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| 2025-05-05 | 139,642 | 46% | 420 | 400 to 550 | 402 | 1.1 | 0.894 | 55% |
| 2025-07-14 | 236,539 | 51% | 464 | 425 to 550 | 425 | 3.0 | 0.998 | 100% |
| 2025-09-08 | 236,476 | 41% | 401 | 380 to 550 | 380 | 3.0 | 0.997 | 100% |
| 2025-12-08 | 273,875 | 51% | 352 | 325 to 550 | 325 | 3.0 | 0.999 | 100% |
| 2026-03-09 | 143,121 | 44% | 458 | 400 to 740 | 400 | 4.0 | 0.914 | 55% |
| 2026-06-08 | 230,437 | 56% | 60 | 60 to 998 | 82 | 0.9 | 0.011 | 0% |

- **In three weeks (July, September, December 2025) one formula reproduces essentially every usable fee: base + 3.0 ppm x deviation, capped at 550 ppm.** Each week's line is fitted on that week.
- In May 2025 (slope 1.1) and March 2026 (slope 4.0, ceiling about 800 ppm) the same form holds approximately. Parameters may have changed within the week; that was not checked.
- In June 2026 most usable swaps (95%) pay 60 ppm, and the form does not describe the rest.
- **The parameters change.** The September 2025 line fails in every other week, because the base moved. Fitting one week and using it for another period would be wrong.
- Minute-to-minute autocorrelation of the median fee is 0.80 to 0.88, except June 2026 (0.15).

## Against the simulator

| | Slipstream pool | Simulator |
|---|---|---|
| Typical level | 3.5 to 4.6 bps in five weeks, 0.6 in June 2026 | base 30 bps |
| Response to 1 bp of price deviation | 0.01 to 0.04 bp | 0.5 bp |
| Direction | same for buys and sells | raises one side, lowers the other |
| Reference price | the pool's own 10-minute average | external oracle |
| Inventory and rival terms | not seen; not tested | yes |

**Consequence for the paper.** Fee timing is worth little when fees move by one or two basis points. The simulated savings must not be read as savings in this pool. Absolute costs also differ because the simulated pools are small relative to the order.

## Limits

- One pool. Only 41 to 56% of swaps are usable, and those that leave liquidity unchanged are probably smaller.
- The contract's own parameters were not read on chain; the rule is inferred.
- Six weeks were chosen in advance of this check but not at random.
- This is calibration context, not validation of the simulator, and it has had no human review.

## Proposed manuscript text (not applied)

> **A real price-responsive fee.** Fees that respond to price deviation exist in practice. For one ETH/USDC pool on Base we recovered per-swap fees from public swap events in six weeks between May 2025 and June 2026. In three of them the fee equals a constant plus a multiple of the distance between the pool price and its ten-minute average, up to a cap; in two more this holds approximately. The parameters change between periods. Typical fees are $3.5$ to $4.6\bps$ in five of the weeks and $0.6\bps$ in the last, against a base of $30\bps$ in our simulator, and respond to price deviation at less than a tenth of the simulated rate. We take this as evidence that the mechanism exists, not as calibration of its size.
