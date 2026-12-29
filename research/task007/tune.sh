# deepfrk: bash tune.sh RUNDIR, from the repository root, PY set
set -e
R=$1; B=target/release/rl_equilibrium_charge_forms; T=research/task007/tune.py
test ! -e $R/selection.json
$PY $T grid $R
while read n q g; do $B tune --seed-base 620000 --n-seeds 10000 --quantity $q --gas $g --rules $R/grid.txt --out $R/tune_$n.csv; date; done < $R/cells.txt
$PY $T select $R
