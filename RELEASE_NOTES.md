# Release 1.0.0

Code and committed results for version 3 of [arXiv:2607.10960](https://arxiv.org/abs/2607.10960), *Execution in Automated Market Makers: A Quadratic Benchmark for Reinforcement Learning*. The matching dataset is tag `v2` of [egpivo/rl-dex-execution](https://huggingface.co/datasets/egpivo/rl-dex-execution) on Hugging Face.

New since the last state of `main`:

- `research/task014`: rules and networks with historical outside prices.
- `research/task015`: other horizons, and a fee of the form observed in one pool.
- `research/recorded-pools`: rules on the recorded history of two pools on Base.
- `research/figures/bellman.py`: Figure 2 of the paper.
- Simulator options for the horizon, outside prices from a file, and the observed-form fee. The defaults give the earlier results.

Not included: exchange candles and pool events (not redistributed), licensed quotes, and part of the code for the comparison with exchange quotes. Exact retraining of the original networks is not established. What can be repeated is listed in `research/README.md`.

Results come from simulation or from replayed history with simulated orders. They are not evidence of live trading performance.
