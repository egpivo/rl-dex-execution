# Task 006 protocol: frozen networks against the best one-step rule

Authorized by the owner on 2026-12-29 as step 1 of the Task 005 decision memo. Written before any path in 560,000-569,999 was simulated. No training, no tuning.

- **Policies.** 18 frozen networks (`../task003/checkpoints.sha256`). The best Task 005A form, quadratic inventory over remaining time (QI), with the parameters frozen in `../task005a/results/selection.json`, in its J_0.25-tuned and mean-tuned versions. References: published lookahead, Task 003 inventory-aware rule, TWAP.
- **Paths.** 560,000-569,999, shared by all policies and by both scenarios: S0 (volatility 0.5) and S1 (0.677664528, constant). All three orderings. Forced completion.
- **Two primary comparisons**, agent-last, S0, average of five retrained networks minus rule: the **mean** against mean-tuned QI, and **J_0.25** against J-tuned QI. Everything else is secondary. S1 measures transfer: nothing was tuned or trained there.
- **Reading.** "Better" only if both the paired path interval (4,000 draws, CVaR recomputed) and the t interval over five runs exclude zero in the same direction; otherwise unresolved. This is a decision rule, not a joint 95% interval. No multiplicity correction.
- **Known asymmetry.** The rules were tuned on 10,000 paths under forced completion; the networks were trained for the mean and selected on 50 paths under the standard rule. QI was chosen as the best of four forms on earlier evaluation paths, so these new paths are its first clean test against the networks.
- Unresolved is not evidence of equivalence.
