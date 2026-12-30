# deepfrk, from the repository root, PY and FROZEN_DIR set: bash run.sh select|eval RUNDIR (eval only after the selection is committed)
set -e
R=$2; B=target/release/rl_equilibrium_charge_forms; T=research/task010; export OMP_NUM_THREADS=1
if [ $1 = select ]; then
  test ! -e $R/checkpoints.json; $PY $T/tune.py grid $R
  $B tune --threads 18 --seed-base 640000 --n-seeds 10000 --rules $R/grid.txt --out $R/tune.csv
  $PY $T/tune.py select $R
  $PY $T/nets.py score $R
else
  test ! -e $R/actions.csv
  { date -u +%FT%TZ; cat SOURCE_COMMIT; shasum -a 256 $B target/release/rl_equilibrium_bridge $R/selection.json $R/checkpoints.json; } > $R/environment.txt
  $PY $T/nets.py eval $R
  for o in before random after; do
    { head -1 $R/actions.csv; grep ",$o," $R/actions.csv; } > $R/actions_$o.csv; grep ":$o:" $R/policies.txt > $R/policies_$o.txt
    $B run --seed-base 670000 --n-seeds 10000 --actions $R/actions_$o.csv --rules $R/policies_$o.txt --out $R/episodes_$o.csv &
  done; wait
fi
date -u +%FT%TZ > $R/$1.DONE
