# Inventory-Based Execution in AMMs

[![arXiv](https://img.shields.io/badge/arXiv-2607.10960-b31b1b.svg)](https://arxiv.org/abs/2607.10960)

Code and results for *Inventory-Based Execution and Reinforcement Learning in Automated Market Makers* by Wen-Ting Wang ([arXiv:2607.10960](https://arxiv.org/abs/2607.10960)).

**All results come from a simulated market.** They are not evidence of savings or profit in a live market.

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

Measure the order in shares, and let buying a share $`u`$ in one step cost $`\alpha u + \beta u^2`$. The cheapest way to buy a share $`r`$ in $`\ell`$ steps is to split it equally, at a total cost of

```math
V_\ell(r) = \alpha r + \beta \, \frac{r^2}{\ell}
```

The proposed charge has the form of the quadratic term. In code it is `QuadraticInverse` in [src/sim/charge_forms.rs](src/sim/charge_forms.rs).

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
JOBS=2 scripts/reproduce_rules.sh 011 out/011                 # evaluation under reversed fees (Tables A18 and A19)
```

Trained networks and data are on [Hugging Face](https://huggingface.co/datasets/egpivo/rl-dex-execution):

```bash
uv run --with huggingface_hub python scripts/fetch_artifacts.py   # about 280 MB into data/
```

## Documentation

| Document | Contents |
|---|---|
| [docs/architecture.md](docs/architecture.md) | State, actions, reward, timing, and training |
| [research/](research/README.md) | One folder per experiment, with a map to the paper |

## Citation

```bibtex
@misc{wang2026inventory,
  author = {Wang, Wen-Ting},
  title  = {Inventory-Based Execution and Reinforcement Learning in Automated Market Makers},
  year   = {2026},
  eprint = {2607.10960},
  archivePrefix = {arXiv}
}
```

MIT license; see [LICENSE](LICENSE).
