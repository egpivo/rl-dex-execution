# deepfrk: bash run.sh RUNDIR (from the repository root; FROZEN_DIR and PY set)
set -e
R=$1; B=target/release/rl_equilibrium_charge_forms
test ! -e $R/S0_episodes.csv
{ date -u +%FT%TZ; cat SOURCE_COMMIT; shasum -a 256 target/release/rl_equilibrium_bridge $B; $PY -V; } > $R/environment.txt
grep -E '^(QI_J|QI_mean|published|t3_aware|twap):' research/task005a/results/policies.txt > $R/policies.txt
for s in S0:0.5 S1:0.6776645280941023; do
  n=${s%:*}; $PY -c "print('seed,sigma'); [print(f'{i},${s#*:}') for i in range(560000,570000)]" > $R/$n.csv
  $PY research/task005b/networks.py $R/$n.csv $R/${n}_actions.csv
  $B run --seed-base 560000 --n-seeds 10000 --rules $R/policies.txt --actions $R/${n}_actions.csv --sigmas $R/$n.csv --out $R/${n}_episodes.csv --out-steps $R/${n}_steps.f32
done
$PY research/task006/analyze.py $R $R/analysis.json
date -u +%FT%TZ > $R/DONE
