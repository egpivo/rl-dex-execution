# From the repository root, PY set: bash run.sh tune|eval RUNDIR (eval only after the selection is committed)
set -e
R=$2; B=target/release/rl_equilibrium_charge_forms; T=research/task011
export B R
if [ $1 = tune ]; then
  test ! -e $R/selection.json; $PY $T/tune.py grid $R
  while read n f; do $B tune --threads 18 --seed-base 690000 --n-seeds 10000 $f --rules $R/grid.txt --out $R/tune_$n.csv < /dev/null; done < $R/cells.txt
  $PY $T/tune.py extend $R | tee $R/firstpass.txt
  while read n f; do test ! -e $R/gridext_$n.txt || $B tune --threads 18 --seed-base 690000 --n-seeds 10000 $f --rules $R/gridext_$n.txt --out $R/tuneext_$n.csv < /dev/null; done < $R/cells.txt
  $PY $T/tune.py select $R
else
  test ! -e $R/neg_one_episodes.csv
  { date -u +%FT%TZ; cat SOURCE_COMMIT; uname -m; shasum -a 256 $B $R/selection.json; } > $R/environment.txt
  xargs -P 3 -L 1 bash -c 'n=$1; shift; $B run --seed-base 700000 --n-seeds 10000 "$@" --rules $R/policies_$n.txt --out $R/${n}_episodes.csv' _ < $R/cells.txt
  $PY $T/analyze.py $R $R/analysis.json; $PY $T/verify.py $R $R/analysis.json > $R/verify.txt
  (cd $R; shasum -a 256 tune*.csv *_episodes.csv > data.sha256)
fi
date -u +%FT%TZ > $R/$1.DONE
