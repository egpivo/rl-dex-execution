#!/usr/bin/env bash
# Extract the pinned original code and artifacts (read-only reference) into .baseline/ and build it.
# Usage: AMM_LAB=/path/to/amm-lab/clone scripts/fetch_baseline.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PIN=f37ee93b80ac6e19088180f3ce3393e3fb68ecbd
: "${AMM_LAB:?set AMM_LAB to a local clone of egpivo/amm-lab}"
[ -e .baseline ] && { echo ".baseline exists; remove it yourself to re-extract" >&2; exit 1; }
mkdir .baseline
git -C "$AMM_LAB" archive "$PIN" Cargo.toml Cargo.lock src scripts/rl_equilibrium data/rl_equilibrium | tar -x -C .baseline
cargo build --manifest-path .baseline/Cargo.toml --release --locked --bin rl_equilibrium_bridge
