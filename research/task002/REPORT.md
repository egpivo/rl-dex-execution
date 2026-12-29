# Task 002 results: training robustness and execution economics

2026-12-29. Simulator evidence only. Plan fixed in advance: [PLAN.md](PLAN.md). Provenance: [results/manifest.json](results/manifest.json). Full numbers: [results/analysis.json](results/analysis.json).

## Answers

1. **How much does it save?** The mean saving is robust. All 15 retrained networks beat lookahead. Agent-last (headline): 14.7 bps on average, runs 13.9 to 15.7, 95% t interval 13.8 to 15.7. The original network saves 13.2 on the same paths, less than all five.
2. **Where from?** A better price before fees, in every ordering. Fees help agent-first (-2.4 bps), do nothing under randomized ordering (+1.1), and cost more agent-last (+9.2, against a price gain of 22.0).
3. **At what risk?** Not dependable. CVaR95 varies by 30 to 53 bps between runs with nearly equal means, and its sign against lookahead changes from run to run in every ordering. The published "45 bps worse" under randomized ordering is a feature of that one network.

## Difference from lookahead, 10,000 fresh paths

| Ordering (lookahead kappa) | Mean: original | Mean: five runs, average [95% t] | CVaR95: original | CVaR95: runs, lowest to highest | CVaR95: average [95% t] |
|---|---:|---:|---:|---:|---:|
| Agent-first (16) | -14.6 | -11.3 [-13.3, -9.2] | -14.3 | -18.0 to +34.8 | +0.5 [-26.1, 27.1] |
| Randomized (8) | -7.2 | -5.7 [-8.0, -3.5] | +25.2 | -25.8 to +15.0 | -12.5 [-33.7, 8.6] |
| Randomized (16) | -5.7 | -4.2 [-6.5, -2.0] | +43.3 | -7.7 to +33.1 | +5.5 [-15.7, 26.7] |
| Agent-last (16) | -13.2 | -14.7 [-15.7, -13.8] | +0.9 | -23.9 to +6.3 | -6.3 [-22.0, 9.4] |

bps, negative favors the DQN. The t intervals describe the training algorithm on **fixed training paths**. The framework seed varies initialization, exploration and replay sampling only.

## Mechanism

- **Price risk on unbought inventory explains most dispersion** (exploratory). The standard deviation of drift is within 0.4 bps of `sqrt(2378 m)` for every policy, where `m` is the mean squared share left after each step.
- **The worst tails also involve the deadline.** In the worst 5% of paths the forced purchase costs 2 to 119 bps depending on the network. Retrained networks force 0.8% to 7.2% of the order at the end, on average; lookahead and TWAP at most 0.1%. Some forced purchase happens on almost every path because actions are fractions of what remains, so its frequency means nothing.
- **Exposure and later cost:** 10 to 14 bps more cost per extra 10% of the order left at step 40, mostly the price of buying it. Association, not a causal effect.

## Mean-tail preference

Averaged over runs, the DQN is preferred up to a tail weight of 0.56 agent-first, 0.44 randomized and 0.77 agent-last, and TWAP above. By run, the crossover with TWAP goes from 0.21 to none. Lookahead is rarely the best of the three. Three DQN-lookahead crossovers and one DQN-TWAP crossover for single networks are unstable under resampling, as is the agent-first average against lookahead.

## Verification

| Check | Result |
|---|---|
| Components sum to shortfall; forced components sum to the forced total (270,000 episodes) | Largest residual 1e-9 bps |
| Python bridge against Rust replay (180,000 DQN episodes) | 5e-10 bps, CSV rounding |
| Shortfall and components rebuilt from step cash flows | Within 0.0007 bps (32-bit storage) |
| Oracle paths identical across policies | Yes |
| Statistics and crossovers recomputed by separate code (`verify.py`) | Match |
| 40-path development test, deepfrk against laptop | Byte-identical |
| `steps.f32` rebuilt from the action strings | Byte-identical |

## Independent review

A separate model review (Fable, 2026-12-29) recomputed every table with its own code and found no numerical error. It raised ten points, all applied: consistent lookahead comparator in the abstract, post-action inventory in the price-risk formula, tail and dispersion kept apart, exploratory analyses labelled, and explicit success rules in the design. No human has reviewed this.

## Lookahead under randomized ordering

Validation selected kappa 8, but on the fresh paths kappa 16 is better on both mean (102.5 against 104.0) and CVaR95 (154.9 against 172.9). Read both randomized rows; the sign of the average tail difference depends on which is used.

## After the results were seen

`supplement.py` (variance shares, forced cost by size, correlations across runs) was added afterwards. It is exploratory.

## Is the modified model justified?

**Yes, as a small staged pilot, not as a full extension.** Current training leaves the main risk unpriced, and the proposed term targets it directly. But a risk-aware lookahead needs no training and could give the same trade-off, so test that first and stop if it does. See [DESIGN-inventory-risk.md](DESIGN-inventory-risk.md).

## Limits

- Five runs estimate a spread poorly. Training-path randomness is not measured.
- The same framework seeds are used in all orderings, so runs are not independent across orderings.
- The evaluation block 500,000-509,999 is now used and cannot confirm a later model.
