# From the repository root, PY and FROZEN_DIR set: bash run.sh dev|tune|eval RUNDIR
# dev: whole pipeline on December 2023, to test the code. tune: 2024. eval: 2025-01 to 2026-11, once, after the selection is committed.
set -e
S=$1; R=$2; B=target/release/rl_equilibrium_charge_forms; T=research/task014
base() { case $1 in tune) echo 1000000;; eval) echo 1100000;; dev) echo 1200000;; esac; }
n() { echo $(($(wc -l < $R/$1_index.csv) - 1)); }
tune() {
  test ! -e $R/selection.json; $PY $T/tune.py grid $R
  $B tune --threads 18 --seed-base $(base $1) --n-seeds $(n $1) --paths $R/$1_paths.csv --rules $R/grid.txt --out $R/tune_hist.csv
  $PY $T/tune.py extend $R | tee $R/firstpass.txt
  test ! -e $R/gridext.txt || $B tune --threads 18 --seed-base $(base $1) --n-seeds $(n $1) --paths $R/$1_paths.csv --rules $R/gridext.txt --out $R/tuneext_hist.csv
  $PY $T/tune.py select $R; }
evaluate() {
  test ! -e $R/$1_episodes.csv
  { date -u +%FT%TZ; git rev-parse HEAD; uname -m; shasum -a 256 $B target/release/rl_equilibrium_bridge $R/selection.json; } > $R/environment.txt
  $PY $T/networks.py $R/$1_paths.csv $R/$1_actions.csv
  $B run --seed-base $(base $1) --n-seeds $(n $1) --paths $R/$1_paths.csv --actions $R/$1_actions.csv --rules $R/policies.txt --out $R/$1_episodes.csv
  $PY $T/analyze.py $R $1 $R/analysis.json; $PY $T/verify.py $R $1 $R/analysis.json > $R/verify.txt; cat $R/verify.txt; }
case $S in dev) tune dev; evaluate dev;; tune) tune tune;; eval) test -e $R/tune.DONE; evaluate eval;; *) exit 2;; esac
date -u +%FT%TZ > $R/$S.DONE
