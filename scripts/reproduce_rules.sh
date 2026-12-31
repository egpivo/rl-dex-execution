#!/usr/bin/env bash
# Re-run the committed rules and compare every mean and CVaR95 with the committed results. No networks needed.
# Usage, from the repository root: [PY=python3] [JOBS=4] scripts/reproduce_rules.sh 008|009|011 OUTDIR [CELL ...]   (default: every cell)
set -euo pipefail
if [ "$1" = _cell ]; then
  n=$2; shift 2; f=${n}_episodes.csv
  $BIN run --seed-base $SEED --n-seeds 10000 "$@" --rules $SRC/results/policies_"$n".txt --out "$D/$f" </dev/null >/dev/null
  "$PY" scripts/compare_rules.py $T $n "$D/$f"
  exit
fi
export T=$1 D=$2 PY=${PY:-python3}; shift 2
case $T in 008) SEED=650000;; 009) SEED=660000;; 011) SEED=700000;; *) echo "task must be 008, 009 or 011" >&2; exit 2;; esac
export SEED SRC=research/task$T BIN=target/release/rl_equilibrium_charge_forms
[ -x $BIN ] || { echo "run: cargo build --release --locked --bins" >&2; exit 2; }
mkdir -p "$D"; "$PY" $SRC/tune.py grid "$D"   # writes cells.txt: cell name and simulator flags
for c in "$@"; do cut -d' ' -f1 "$D/cells.txt" | grep -qxF "$c" || { echo "unknown cell: $c" >&2; exit 2; }; done
want=" $* "
while read -r n f; do
  [ $# -eq 0 ] || [[ $want == *" $n "* ]] || continue
  # the Task 009 baseline file also holds the networks' episodes, so the rules alone cannot rebuild it
  if [ "$T $n" = "009 base" ]; then echo "SKIP  base (needs the trained networks)" >&2; continue; fi
  echo "_cell $n${f:+ $f}"   # a trailing blank would make xargs join two lines
done < "$D/cells.txt" | xargs -P "${JOBS:-4}" -L 1 bash "$0" && echo "all cells within 0.05 bps"
