# deepfrk, from the repository root, PY and FROZEN_DIR set: bash run.sh tune|eval RUNDIR (eval only after selection is committed)
set -e
R=$2; B=target/release/rl_equilibrium_charge_forms; T=research/task009
export B R
if [ $1 = tune ]; then
  test ! -e $R/selection.json; $PY $T/tune.py grid $R
  while read n f; do $B tune --threads 18 --seed-base 640000 --n-seeds 10000 $f --rules $R/grid.txt --out $R/tune_$n.csv < /dev/null; done < $R/cells.txt
  while read n f; do $B tune --threads 18 --seed-base 640000 --n-seeds 10000 $f --rules $R/grid2.txt --out $R/tune2_$n.csv < /dev/null; done < $R/cells.txt
  $PY $T/tune.py select $R
else
  test ! -e $R/base_episodes.csv
  { date -u +%FT%TZ; cat SOURCE_COMMIT; shasum -a 256 $B target/release/rl_equilibrium_bridge $R/selection.json; } > $R/environment.txt
  $PY $T/networks.py $R
  sed 's/^/x /' $R/cells.txt | xargs -P 17 -L 1 bash -c 'n=$2; shift 2; a=; test $n = base && a="--actions $R/base_actions.csv"; $B run --seed-base 660000 --n-seeds 10000 "$@" $a --rules $R/policies_$n.txt --out $R/${n}_episodes.csv' _
fi
date -u +%FT%TZ > $R/$1.DONE
