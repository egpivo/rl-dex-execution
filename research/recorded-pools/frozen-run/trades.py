"""Part A, step 1: single large trades and what follows, one pool and one week. Recorded states only (the replay is exact).
Usage: trades.py est|test WEEK POOL OUT.pkl"""
import sys,json,bisect,collections,pickle,zipfile,io,os,datetime as D
import numpy as np, duckdb
from weeks import weeks
SET,WEEK,POOL,OUT=sys.argv[1:5]; OFF=0; assert WEEK in weeks(SET)
ROOT='/mnt/d/onchain-data/research_scratch/rl-dex-v3-feasibility/final-'+SET+'/'; H=[1,2,5,15,30,150,450]; G=1686789347; WARM=1000
W=json.load(open(f'params_{SET}.json'))
S,E=W[WEEK]['S'],W[WEEK]['E']; FEE=.0005
def candles(sym,t0,t1):
    a=np.full(t1-t0,np.nan); m=set()
    for t in range(t0,t1,86400): m.add(D.datetime.fromtimestamp(t,D.timezone.utc).strftime('%Y-%m'))
    m.add(D.datetime.fromtimestamp(t1-1,D.timezone.utc).strftime('%Y-%m'))
    for k in sorted(m):
        z=zipfile.ZipFile(os.path.expanduser(f'~/data/binance/raw/klines_1s/{sym}/{sym}-1s-{k}.zip')); f=io.TextIOWrapper(z.open(z.namelist()[0]))
        for l in f:
            p=l.split(',',5)
            try: o=int(p[0])
            except ValueError: continue
            o//=1000000 if o>1e14 else 1000
            if t0<=o<t1: a[o-t0]=float(p[4])
            elif o>=t1: break
    return a
T0=G+2*(S-WARM)-60; T1=G+2*E+60
def price():
    c=f'{ROOT}px_{WEEK}.npy'
    if os.path.exists(c): return np.load(c)
    e,u=candles('ETHUSDT',T0,T1),candles('USDCUSDT',T0,T1); assert np.isfinite(e[0]) and np.isfinite(u[0]); json.dump({'seconds':len(e),'ETHUSDT':int(np.isnan(e).sum()),'USDCUSDT':int(np.isnan(u).sum())},open(f'{ROOT}px_{WEEK}.gaps.json','w')); a=e/ffill(u); np.save(c+f'.{os.getpid()}.npy',ffill(a)); os.replace(c+f'.{os.getpid()}.npy',c); return np.load(c)
def ffill(a):
    i=np.where(np.isfinite(a),np.arange(len(a)),0); np.maximum.accumulate(i,out=i); return a[i]
X=price()
def ex(b,off=None):   # log exchange price known at block b: close of the second that ends at its time stamp, shifted
    return float(np.log(X[G+2*b-T0-1+(OFF if off is None else off)]))
def main():
    c=duckdb.connect(); c.execute('set threads=3'); k=sorted(v['S'] for v in W.values()).index(S); net=collections.defaultdict(int)
    for lo,hi,a in c.execute(f"select lo,hi,sum(case when ev='Mint' then amt::decimal(38,0) else -amt::decimal(38,0) end)::varchar from read_parquet('{ROOT}net/*.parquet') where pool='{POOL}' and bk<={k} group by all").fetchall():
        net[lo]+=int(a); net[hi]-=int(a)
    ev=c.execute(f"select b,l,any_value(e),any_value(h),any_value(d) from read_parquet('{ROOT}ev/*.parquet') where p='{POOL}' and b>={S-WARM} and b<{E} group by b,l order by b,l").fetchall()
    ix=sorted(t for t in net if net[t]); V=450   # ticks kept on each side: 4.5%
    def add(t,a):
        o=net[t]; net[t]=o+a
        if o==0 and a: bisect.insort(ix,t)
        elif o and net[t]==0: ix.pop(bisect.bisect_left(ix,t))
    def book(tk):
        i=bisect.bisect_left(ix,tk-V); j=bisect.bisect_right(ix,tk+V); base=sum(net[t] for t in ix[:i]) ; return ix[i:j],[float(net[t]) for t in ix[i:j]],float(base)
    sp=lambda d:2*np.log(int(d['sqrtPriceX96'])/2**96)+np.log(1e12)
    p=None; tk=None; out=[]; pend=collections.defaultdict(list); path={}; last=None; i=0; n=len(ev); allG=[]
    def end(b,nb):   # state after block b holds until nb-1
        path[b]=p
        for q in sorted(x for x in pend if b<=x<nb):
            bk=book(tk)
            for r in pend.pop(q): r['G'][q-r['b']]=p; r['late']=bk if q-r['b']==30 else r['late']
    while i<n:
        b=ev[i][0]
        if last is not None and b!=last and p is not None: end(last,b)
        last=b; h=ev[i][3]; j=i; p0,t0=p,tk; sw=[]; bk0=None
        while j<n and ev[j][0]==b and ev[j][3]==h:
            e=ev[j][2]; d=json.loads(ev[j][4])
            if e=='Swap':
                if not sw and p is not None and b>=S: bk0=True
                if bk0 is True and abs(sp(d)-p)>=.5e-4: bk0=book(tk)
                sw.append((int(d['amount0']),int(d['amount1']))); p=sp(d); tk=int(d['tick'])
            else:
                a=int(d['amount'])*(1 if e=='Mint' else -1)
                if b>=S and a: add(int(d['tickLower']),a); add(int(d['tickUpper']),-a)
            j+=1
        i=j
        if not sw or p0 is None or b<S or b+450>=E: continue
        s=1 if p>p0 else -1; J=s*(p-p0)*1e4
        if J<1: continue
        if any((x[0]<0)!=(s>0) for x in sw): continue        # both directions
        z=ex(b); g0,g1=s*(p0-z)*1e4,s*(p-z)*1e4
        if abs(g1)<=abs(g0): continue                         # must widen the gap
        if not isinstance(bk0,tuple): bk0=book(t0)
        r={'b':b,'s':s,'J':J,'g0':g0,'x':abs(sum(x[0] for x in sw))/1e18,'usd':abs(sum(x[1] for x in sw))/1e6,'book':bk0,'late':None,'G':{}}
        out.append(r)
        for q in H: pend[b+q].append(r)
    end(last,E)
    for r in out:
        r['G']={q:r['s']*(v-ex(r['b']+q))*1e4 for q,v in r['G'].items()}; r['S30']=ex(r['b']+30)-np.log(1e12); r['drift']=r['s']*(ex(r['b']+150)-ex(r['b']))*1e4
    out=[r for r in out if len(r['G'])==len(H) and r['late']]
    off={}
    B=sorted(path); 
    for o in range(-10,3): off[o]=float(np.std([path[b]*1e4-ex(b,o)*1e4 for b in B[::3] if b>=S]))
    pickle.dump({'week':WEEK,'pool':POOL,'offset':OFF,'trades':out,'gap_sd_by_offset':off},open(OUT,'wb'))
    print(WEEK,POOL[:6],'trades',len(out),'by size 1-3/3-10/10+',[sum(a<=r['J']<z for r in out) for a,z in((1,3),(3,10),(10,1e9))],'gap sd by offset',{k:round(v,3) for k,v in off.items()})
if __name__=='__main__': main()
