# Code import

The original paper's code, copied from `egpivo/amm-lab@f37ee93b80ac6e19088180f3ce3393e3fb68ecbd` on 2026-12-29.

- **Copied unchanged:** `Cargo.toml`, `Cargo.lock`, `LICENSE`, `src/sim/`, `src/bin/rl_equilibrium_*.rs`, `scripts/rl_equilibrium/`.
- **Changed:** `src/lib.rs` declares only the `sim` module. The crate keeps the name `amm-lab`, and a few unused dependencies remain, so the other files stay byte-identical.
- **Not copied:** checkpoints and result files. `data/rl_equilibrium/` is ignored by Git. `make verify` and the figure scripts need those files; get them from `amm-lab` or regenerate them.

## Checks after the move

| Check | Result |
|---|---|
| `cargo build --release --locked --bins`, `cargo test --release --locked` | Pass, 17 tests |
| `rl_equilibrium_reference --n-seeds 300` against the original CSV | Byte-identical, 6,000 rows |
| `research/baseline-audit/probe.py` on the new build (520 episodes, 120 of them DQN) | Same output as on the original, apart from run time |

Training was not re-run.
