# Compute steps, run on the compute host after data.sh. Usage: run.sh est|test PYTHON   (expects data.sh's output in out_SET)
set -e; SET=$1; PY=$2; D=out_$SET
( cd sim && cargo build --release 2>&1 | tail -1 )
for w in $($PY -c "from weeks import weeks; print(*weeks('$SET'))"); do for p in 0xd0b5 0xb2cc; do echo $w $p; done; done | xargs -P 6 -L 1 sh -c $PY' prep.py '$SET' $0 $1 '$D' '$D'/st_$0_$1.bin' > $D/prep.txt
cat $D/prep.txt; $PY jobs.py $SET $D; time ./sim/target/release/final $D res_$SET.bin weeks.txt jobs.txt
if [ $SET = est ]; then $PY parta_freeze.py $D $D/parta.json; $PY -c "import json;a,b=(json.load(open(f)) for f in('$D/parta.json','PARTA_FREEZE.json'));assert all(abs(x-y)<1e-9 for k in b for f in 'ma' for x,y in zip(a[k][f],b[k][f]))"; fi
$PY evaluate.py $SET $D res_$SET.bin > report_$SET.txt; echo RUNDONE
