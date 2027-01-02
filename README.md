# A quadratic execution benchmark for AMMs

[![arXiv](https://img.shields.io/badge/arXiv-2607.10960-b31b1b.svg)](https://arxiv.org/abs/2607.10960)

Code and results for *Execution in Automated Market Makers: A Quadratic Benchmark for Reinforcement Learning* by Wen-Ting Wang ([arXiv:2607.10960](https://arxiv.org/abs/2607.10960); this code goes with version 3; versions 1 and 2 had other titles).

How much does reinforcement learning add beyond a simple execution policy with an economic interpretation? The paper studies an empirically selected rule that charges for unbought inventory by a quadratic term with one tuned coefficient, and measures what trained networks add to the tuned rule.

| Setting | Result (implementation shortfall, tuned for the mean) |
|---|---|
| Simulated markets, eight actions | 7 to 20 bps below linear urgency in all 51 combinations of market and ordering in which fees are constant or reward trades toward the outside price |
| The same, free trade sizes and routes | A further 5 to 15 bps lower at baseline; equal slices become a strong rival in the mean, and are ahead when the trader acts last |
| Two recorded pools on Base, five held-out weeks, modeled recovery | 1.1 to 2.1 bps below linear urgency; no consistent difference from equal slices |
| Deep Q-networks, same eight actions, simulated | 3.5 bps ahead of the rule on average when the trader acts last in a step, behind it in the other two orderings |

No order was sent to a live market. In the recorded-pool experiment the history is real, and the market's recovery from the trader's own purchases and sales is a model.

## Method

### Problem

A trader buys $`Q`$ units of $`Y`$ in $`H`$ steps from two constant-product pools $`i \in \{A, B\}`$ with reserves $`(x_i, y_i)`$. Buying $`q`$ from pool $`i`$ at fee $`f_i`$ costs

```math
c_i(q) = \frac{1}{1 - f_i} \cdot \frac{x_i \, q}{y_i - q}
```

plus gas $`g`$ for each pool touched. Each action sends a fraction of the remaining inventory $`R_t`$ to each pool (eight actions, including waiting). Anything left after the last step is bought at once.

The cost of an episode is the implementation shortfall, in bps of order notional at the arrival price $`S_0`$, where $`n_t`$ is the number of pools touched:

```math
\mathrm{IS} = \frac{10^4}{Q S_0} \left( \sum_t \Big[ \sum_i c_i(q_{i,t}) + g \, n_t \Big] - Q S_0 \right)
```

### Market response

The pool fees react to the trader. With inventory imbalance $`z_i`$, relative gap $`m_i`$ between the pool mid price and the outside price, and rival pool $`-i`$,

```math
f_i^{\mathrm{buy}} = \mathrm{clip}\big( \bar f + a_{\mathrm{own}} z_i + a_{\mathrm{riv}} z_{-i} + a_{\mathrm{orc}} m_i \big)
```

and the sell fee reverses the sign of the three response terms. Fee-sensitive noise traders and an arbitrageur trade in the same pools.

### One-step rules

At each step a rule picks the action that minimizes the premium of trading now over the outside price $`S_t`$, plus a charge $`U_t`$ for what is still to be bought:

```math
a_t = \arg\min_{a} \Big\{ \sum_i \big( c_i(q_i(a)) - q_i(a) S_t \big) + g \, n(a) + U_t(a) \Big\}
```

Let $`R'`$ be the inventory left after action $`a`$, and $`\ell = H - t - 1`$ the number of steps left.

| Rule | Charge $`U_t`$ for $`\ell \ge 1`$ |
|---|---|
| Linear urgency (benchmark) | $`\kappa \, \rho \, S_t R' / \ell`$ |
| **Quadratic urgency (proposed)** | $`\dfrac{\chi}{10^4} \, Q S_t \left( \dfrac{R'}{Q} \right)^2 \dfrac{1}{\ell}`$ |

At $`\ell = 0`$ both rules charge $`\rho S_t R'`$, where $`\rho`$ is the penalty rate for unfilled inventory.

The quadratic rule has one coefficient, $`\chi`$, and needs no training.

### Why quadratic

Measure the order in shares, and let buying a share $`u`$ in step $`j`$ cost $`b_j u + \beta u^2`$, with quotes $`b_j`$ that vary independently around a mean $`\alpha`$. The Bellman equation then has a classical closed-form solution: the least expected cost of buying a share $`r`$ in $`\ell`$ steps is

```math
V_\ell(r) = \alpha r + \beta \, \frac{r^2}{\ell} - k_\ell
```

where $`k_\ell`$ does not depend on $`r`$, and the optimal purchase with $`\ell`$ steps to follow is an even pace plus a reaction to the quote $`b`$:

```math
u^* = \frac{r}{\ell + 1} + \frac{\ell}{\ell + 1} \, \frac{\alpha - b}{2 \beta}
```

The proposed charge has the form of the quadratic term only. It leaves out $`\alpha r`$, and its coefficient $`\chi`$ is tuned rather than set to $`\beta`$. The form was selected empirically among four, with evaluation paths contributing to the choice (the tuning paths rank it first as well), and not derived from this solution, and it is not claimed to be optimal. Section 3.3 and Supplement S8.3 of the paper compare the two policies. In code it is `QuadraticInverse` in [src/sim/charge_forms.rs](src/sim/charge_forms.rs).

The paper compares these rules with scheduled trading and a deep Q-network.

## Quick start

Needs Rust 1.92.

```bash
cargo build --release --locked --bins
cargo test --release --locked
```

Re-run the committed rules (no network needed):

```bash
uv venv --python 3.10 .venv && uv pip install --python .venv/bin/python -r research/task002/requirements.txt
export PY=.venv/bin/python
JOBS=4 scripts/reproduce_rules.sh 008 out/008 base const_30   # two of 17 markets
JOBS=4 scripts/reproduce_rules.sh 009 out/009                 # every market except the baseline
JOBS=2 scripts/reproduce_rules.sh 011 out/011                 # evaluation under reversed fees (Tables S20 and S21)
mkdir -p out/A out/B
bash research/task015/run.sh A dev out/A                      # other horizons, short test on development seeds
bash research/task015/run.sh B dev out/B                      # fee of the observed form, same
```

Trained networks and data are on [Hugging Face](https://huggingface.co/datasets/egpivo/rl-dex-execution):

```bash
uv run --with huggingface_hub python scripts/fetch_artifacts.py   # about 580 MB into data/
```

The main numbers on the recorded pools can be recomputed from the downloaded result file:

```bash
gunzip -k data/recorded-pools/res_test.bin.gz
$PY research/recorded-pools/recheck.py data/recorded-pools/res_test.bin data/recorded-pools/jobs.json
```

What can and cannot be repeated from public files is listed in [research/README.md](research/README.md#what-can-be-repeated).

## Documentation

| Document | Contents |
|---|---|
| [docs/architecture.md](docs/architecture.md) | State, actions, reward, timing, and training |
| [research/](research/README.md) | One folder per experiment, with a map to the paper |

## Citation

```bibtex
@misc{wang2026execution,
  author = {Wang, Wen-Ting},
  title  = {Execution in Automated Market Makers: A Quadratic Benchmark for Reinforcement Learning},
  year   = {2026},
  eprint = {2607.10960},
  archivePrefix = {arXiv}
}
```

MIT license; see [LICENSE](LICENSE).
