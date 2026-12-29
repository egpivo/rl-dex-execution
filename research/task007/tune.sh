# deepfrk: bash tune.sh RUNDIR, from the repository root, PY set
set -e
R=$1; B=target/release/rl_equilibrium_charge_forms; T=research/task007/tune.py
test ! -e $R/selection.json
$PY $T grid $R
for f in grid:tune grid2:tune2; do while read n q g; do $B tune --seed-base 620000 --n-seeds 10000 --quantity $q --gas $g --rules $R/${f%:*}.txt --out $R/${f#*:}_$n.csv; date; done < $R/cells.txt; done
$PY $T select $R
