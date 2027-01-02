"""Usage: export.py est|test. Light export of the pool events (run where the data are). One compact file per week and pool."""
import json,os,sys,pickle,gzip,duckdb
from weeks import weeks
SET=sys.argv[1]; ROOT=f'/mnt/d/onchain-data/research_scratch/rl-dex-v3-feasibility/final-{SET}/'; W=json.load(open(f'params_{SET}.json')); OUT=f'out_{SET}/'; os.makedirs(OUT,exist_ok=True)
assert sorted(W)==sorted(weeks(SET))
c=duckdb.connect(); c.execute('set threads=2')
P={r[0][:6]:r[0] for r in c.execute(f"select distinct p from read_parquet('{ROOT}ev/*.parquet')").fetchall()}
for k,w in enumerate(sorted(W)):
    S,E=W[w]['S'],W[w]['E']
    for s in('0xd0b5','0xb2cc'):
        f=f'{OUT}ev_{w}_{s}.pkl.gz'
        if os.path.exists(f): continue
        pool=P[s]
        net=c.execute(f"select lo,hi,sum(case when ev='Mint' then amt::decimal(38,0) else -amt::decimal(38,0) end)::varchar from read_parquet('{ROOT}net/*.parquet') where pool='{pool}' and bk<={k} group by all").fetchall()
        ev=[]
        for b,l,e,d in c.execute(f"select b,l,any_value(e),any_value(d) from read_parquet('{ROOT}ev/*.parquet') where p='{pool}' and b>={S-1000} and b<{E} group by b,l order by b,l").fetchall():
            d=json.loads(d)
            ev.append((b,l,0,int(d['sqrtPriceX96']),int(d['tick']),int(d['liquidity']),int(d['amount0']),int(d['amount1'])) if e=='Swap' else (b,l,1 if e=='Mint' else -1,int(d['tickLower']),int(d['tickUpper']),int(d['amount'])))
        pickle.dump({'net':[(a,b,int(x)) for a,b,x in net],'ev':ev},gzip.open(f+'.tmp','wb',3)); os.replace(f+'.tmp',f); print(w,s,len(ev),flush=True)
print('DONE',flush=True)
