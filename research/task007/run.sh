# deepfrk: bash run.sh RUNDIR E1.csv, from the repository root, PY and FROZEN_DIR set, after selection is committed
set -e
R=$1; B=target/release/rl_equilibrium_charge_forms
test ! -e $R/S1_actions.csv
{ date -u +%FT%TZ; cat SOURCE_COMMIT; shasum -a 256 target/release/rl_equilibrium_bridge $B $R/selection.json $2; $PY -V; } > $R/environment.txt
$PY research/task007/scenarios.py $2 $R
$PY research/task007/networks.py $R
while read n q g; do $B run --seed-base 630000 --n-seeds 10000 --quantity $q --gas $g --rules $R/policies_$n.txt --actions $R/${n}_actions.csv --out $R/${n}_episodes.csv; done < $R/cells.txt
for s in S1 S2; do $B run --seed-base 610000 --n-seeds 10000 --sigmas $R/$s.csv --rules $R/policies_mix.txt --actions $R/${s}_actions.csv --out $R/${s}_episodes.csv; done
date -u +%FT%TZ > $R/RUN_DONE
