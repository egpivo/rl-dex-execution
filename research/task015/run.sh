# From the repository root, PY set: bash run.sh A|B dev|tune|eval RUNDIR
# dev: the whole pipeline on development seeds, to test the code. eval: once, after the selection is committed.
set -eo pipefail
X=$1; S=$2; R=$3; B=target/release/rl_equilibrium_charge_forms; T=research/task015; TH=${TH:-18}
if [ $X = A ]; then CELLS="h15 h30 h50 h90"; TB=720000; EB=800000; EN=40000; else CELLS=fee; TB=740000; EB=750000; EN=10000; fi
TN=10000; if [ $S = dev ]; then TB=30000; EB=30000; EN=500; TN=500; fi
flags() { if [ $X = A ]; then echo --horizon ${1#h}; else echo --observed-fee 325:3:550; fi; }
tune() {
  test ! -e $R/selection.json; $PY $T/tune.py grid $X $R
  for c in $CELLS; do $B tune --threads $TH --seed-base $TB --n-seeds $TN $(flags $c) --rules $R/grid.txt --out $R/tune_$c.csv; done
  $PY $T/tune.py extend $X $R | tee $R/firstpass.txt
  for c in $CELLS; do test ! -e $R/gridext_$c.txt || $B tune --threads $TH --seed-base $TB --n-seeds $TN $(flags $c) --rules $R/gridext_$c.txt --out $R/tuneext_$c.csv; done
  $PY $T/tune.py select $X $R; }
evaluate() {
  for c in $CELLS; do test ! -e $R/${c}_episodes.csv; done
  { date -u +%FT%TZ; git rev-parse HEAD; uname -m; shasum -a 256 $B $R/selection.json $R/policies_*.txt $T/*.md $T/*.py $T/*.sh $T/predictions.json; } > $R/environment.txt
  p=
  for c in $CELLS; do
    if [ $X = A ]; then st=; else st="--out-steps $R/${c}_steps.f32"; fi
    $B run --seed-base $EB --n-seeds $EN $(flags $c) --rules $R/policies_$c.txt --out $R/${c}_episodes.csv $st &
    p="$p $!"; done
  for q in $p; do wait $q; done
  $PY $T/analyze.py $X $R $EB $EN; $PY $T/verify.py $X $R | tee $R/verify.txt
  (cd $R; shasum -a 256 tune*.csv *_episodes.csv $(ls *_steps.f32 2>/dev/null) > data.sha256); }
case $S in dev) tune; evaluate;; tune) tune;; eval) test -e $R/tune.DONE; evaluate;; *) exit 2;; esac
date -u +%FT%TZ > $R/$S.DONE
