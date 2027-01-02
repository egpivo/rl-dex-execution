"""Usage: extract.py est|test. All weeks of the set: liquidity changes by tick and bucket (bucket = number of week starts at or before the block), and each week's events. Resumable, read-only on the lake."""
import duckdb,glob,os,json,time,pyarrow.parquet as pq
B='/mnt/d/onchain-data/amm/uniswap_v3_fragmentation/base/raw/pool_events/chain_id=8453/'; import sys
from weeks import weeks; SET=sys.argv[1]; weeks(SET); O=f'/mnt/d/onchain-data/research_scratch/rl-dex-v3-feasibility/final-{SET}/'
W=json.load(open(f'params_{SET}.json')); assert sorted(W)==sorted(weeks(SET)); WS=sorted((v['S'],v['E']) for v in W.values()); A="('0xb2cc224c1c9fee385f8ad6a55b4d94e92359dc59','0xd0b53d9277642d899df5c87a3966a349a798f224')"
os.makedirs(O+'net',exist_ok=True); os.makedirs(O+'ev',exist_ok=True); os.makedirs(O+'tmp',exist_ok=True); t=time.time()
c=duckdb.connect(); c.execute(f"set threads=4; set memory_limit='6GB'; set temp_directory='{O}tmp'; set preserve_insertion_order=false")
J=lambda k:f"decoded_json->>'{k}'"; bucket='+'.join(f'(case when block_number>={s} then 1 else 0 end)' for s,_ in WS); win=' or '.join(f'(block_number>={s-1000} and block_number<{e})' for s,e in WS); last=max(e for _,e in WS)
def rng(f):
    m=pq.ParquetFile(f).metadata; i=[m.schema.column(k).name for k in range(m.num_columns)].index('block_number'); s=[m.row_group(k).column(i).statistics for k in range(m.num_row_groups)]
    return (min(x.min for x in s),max(x.max for x in s)) if all(x is not None and x.has_min_max for x in s) else (0,1<<60)
def out(q,sql):
    c.execute(f"copy ({sql}) to '{q}.tmp' (format parquet)"); os.replace(q+'.tmp',q)
for e in('Swap','Mint','Burn'):
    for f in sorted(glob.glob(B+f'event={e}/**/*.parquet',recursive=True)):
        nm=f[len(B):].replace('/','_'); lo,hi=rng(f)
        if lo>=last: continue
        q=O+'ev/'+nm
        if any(lo<y and hi>=s-1000 for s,y in WS) and not os.path.exists(q):
            out(q,f"select pool_address p,event_name e,block_number b,log_index l,any_value(transaction_hash) h,any_value(decoded_json) d,count(*) k from read_parquet('{f}',hive_partitioning=false) where pool_address in {A} and ({win}) group by all")
        q=O+'net/'+nm
        if e!='Swap' and not os.path.exists(q):
            out(q,f"""with r as (select pool_address p,block_number b,log_index l,any_value(decoded_json) decoded_json,count(*) k from read_parquet('{f}',hive_partitioning=false) where pool_address in {A} and block_number<{last} and {J('amount')}<>'0' group by all)
              select p as pool,'{e}' ev,{bucket.replace('block_number','b')} bk,cast({J('tickLower')} as int) lo,cast({J('tickUpper')} as int) hi,sum(cast({J('amount')} as decimal(38,0)))::varchar amt,count(*)::bigint n,(sum(k)-count(*))::bigint dup from r group by all""")
        print(nm,lo,hi,round(time.time()-t),flush=True)
print(c.execute(f"select pool,ev,bk,sum(n)::bigint,sum(dup)::bigint from read_parquet('{O}net/*.parquet') group by all order by all").fetchall())
print('DONE',round(time.time()-t))
