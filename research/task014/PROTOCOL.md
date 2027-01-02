# Task 014 protocol: historical outside prices

**Status: approved by the author on 2026-12-31 for tuning and one evaluation.** At approval, no policy had been run on any price from 2024 or later. December 2023 was used only to test the code; some of its results were seen while checking intervals, and no rule here was changed because of them.

## Question

The simulator draws the outside price from a Gaussian process. With eight actions, does quadratic urgency still have a lower mean cost than linear urgency and tuned TWAP when the outside price follows real one-minute ETH prices?

Pools, noise flow, arbitrage, fees and gas stay simulated at baseline. The result cannot say anything about real liquidity, order flow, fees or profit.

## Prices

- Binance ETHUSDT one-second candles, monthly files checked against the published checksums. They are trades against USDT, not quotes.
- Episodes start on each hour, UTC, and use 52 prices one minute apart: 51 for the 50 steps and one that the simulator stores but no policy or cost uses. Price k is the close of the second that ends k minutes after the start, so it is known at that time. Episodes do not overlap.
- Excluded: a missing second, a minute without a trade, and the first hour of each month (its first price is in the previous file). The rule was fixed before the counts were seen.
- Prices are rescaled to the simulator's starting price of 1,000. Trends are kept.

| Set | Period | Episodes | Calendar weeks | Seeds |
|---|---|---:|---:|---|
| Code test | December 2023 | 743 | 5 | 1,200,000 on |
| Tuning | 2024 | 8,772 | 53 | 1,000,000 on |
| Evaluation, once | January 2025 to November 2026 | 16,753 | 100 | 1,100,000 on |

The seed sets noise flow, arbitrage and ordering, and is shared by all policies. File hashes: `results/manifest.json`.

## Policies and tuning

Grids, objectives, tie rules and the single extension of a grid at its upper edge are those of Task 011. Every rule and schedule is tuned on 2024 in each ordering, once for the mean and once for J_0.25 = 0.75 mean + 0.25 CVaR95, with forced completion. Also run, not retuned: the same policies with baseline coefficients, the frozen lookahead, the every-step TWAP, and the 18 frozen networks. No network is trained.

The selection is committed before evaluation starts. The evaluation script needs the tuning marker but cannot check the commit, so the commit hash is recorded by hand before the start.

## Analysis

Differences are other policy minus quadratic urgency on the same episodes; positive favours quadratic urgency. Intervals resample whole weeks, 20,000 draws, percentile. Weeks are seven-day blocks from the start of the period; episodes within a week need not be independent.

**Primary, six comparisons.** Mean cost, eight actions, all tuned for the mean: against linear urgency and against tuned TWAP, in three orderings. Bonferroni intervals at 5%/6.

**Reading, fixed now.**

| Result | Report |
|---|---|
| All six intervals above zero | The mean advantage also holds on these price paths |
| Any interval below zero | The rule loses in that comparison; the claim is limited to simulated prices or to the other orderings |
| Otherwise | Unresolved where the interval contains zero; this is not evidence of equality |

**Secondary, uncorrected.** CVaR95 and J_0.25; free sizes against equal slices and linear urgency; baseline coefficients; the average of the five retrained networks against the rule, where the week interval and the run interval must both exclude zero; the mean difference without the drift component. The last is reported beside the primary result and never replaces it.

**All outcomes are reported.** Nothing is rerun with other settings, periods, assets or episode lengths after the evaluation is seen.

## Known limits, stated in advance

- The volatility and frequency of large moves in 2024 to August 2026 were described in the paper before this protocol. No policy result was.
- The policies' forms were chosen on simulated prices. This is a transfer test of form with retuned coefficients.
- Trends add noise to the mean. An unresolved result is possible.
- The outside price does not react to simulated trades.
- Large moves, clustering and trends change together. The test does not separate them.

## Checks

A Gaussian path given as input reproduces simulated results exactly, for five rules and three orderings. Observations and purchases up to a step do not change when later prices do. Network actions replayed by the rule runner give the same cost. Components add to the shortfall, every order completes, every episode appears once. `verify.py` recomputes estimates and intervals with separate code. On the code-test month its intervals differ from the bootstrap in 40 of 729 numbers with the five real weeks, too few for its approximation; the run with 100 shorter blocks is the relevant check and is recorded in `results/README.md`.
