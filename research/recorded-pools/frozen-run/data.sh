# Data steps, run where the event lake is (light work). Usage: data.sh est|test PYTHON
set -e; set -o pipefail; SET=$1; PY=$2; U=0xd0b53d9277642d899df5c87a3966a349a798f224; V=0xb2cc224c1c9fee385f8ad6a55b4d94e92359dc59; mkdir -p out_$SET
W=$($PY -c "from weeks import weeks; print(*weeks('$SET'))")
$PY week_params.py $SET; echo PARAMS
$PY extract.py $SET > out_$SET/extract.log 2>&1; tail -1 out_$SET/extract.log
$PY export.py $SET
each() { for w in $W; do for p in $U $V; do echo $w $p; done; done; }
for w in $W; do $PY trades.py $SET $w $U out_$SET/a_${w}_0xd0b5.pkl; done                         # also writes the exchange prices of the week
for w in $W; do echo $w; done | xargs -P 2 -I{} $PY trades.py $SET {} $V out_$SET/a_{}_0xb2cc.pkl
each | xargs -P 4 -L 1 bash -c 'nice '$PY' replay.py '$SET' $0 $1 out_'$SET'/replay_$0_${1:0:6}.json > out_'$SET'/replay_$0_${1:0:6}.txt 2>&1'
cat out_$SET/replay_*.txt; cp params_$SET.json /mnt/d/onchain-data/research_scratch/rl-dex-v3-feasibility/final-$SET/px_* out_$SET/; echo DATADONE
