"""Pool states at every possible order, from the recorded events of one week and pool.
First: just before the first swap of the block (after liquidity changes that precede it). Last: just after the last swap of the next block.
A block without a swap: the state in it with the least active liquidity. Usage: prep.py est|test WEEK POOL DATA OUT"""
import sys,json,gzip,pickle,bisect,collections,numpy as np
from math import log
from weeks import weeks
SET,WEEK,POOL,D,OUT=sys.argv[1:6]; W=json.load(open(f'{D}/params_{SET}.json')); assert WEEK in weeks(SET); w=W[WEEK]; S,E=w['S'],w['E']; SLIP=POOL=='0xb2cc'; V=900; L12=log(1e12)
z=pickle.load(gzip.open(f'{D}/ev_{WEEK}_{POOL}.pkl.gz')); px=np.log(np.load(f'{D}/px_{WEEK}.npy')); ex=px[2*(np.arange(S,E)-S+1000)+59]
net=collections.defaultdict(int)
for lo,hi,a in z['net']: net[lo]+=a; net[hi]-=a
ix=sorted(t for t in net if net[t])
def add(t,a):
    o=net[t]; net[t]=o+a
    if o==0 and a: bisect.insort(ix,t)
    elif o and net[t]==0: ix.pop(bisect.bisect_left(ix,t))
def conf(b):
    if not SLIP: return (500,500,0,0,0),600
    x=[s for c,s in w['changes'] if c<b][-1]
    assert x['ago'][0]<=2000; return (list(x['cfg'])+[0,0])[:5],x['ago'][0]   # the warm-up covers 1000 blocks
T=[];C=[];VV=[]
def cum(x): i=bisect.bisect_right(T,x)-1; return C[i]+VV[i]*(x-T[i])
def close(b,t):
    if VV and VV[-1]==t: return
    C.append(C[-1]+VV[-1]*(2*b-T[-1]) if VV else 0); T.append(2*b); VV.append(t)
need={}
for h in range(168):
    for k in range(50): b=S+1800*h+30*k; need[b]=(h,k,0); need[b+1]=(h,k,1)
p=tk=None; L=0; wrote=False; rec={}; pend=np.full(E-S,np.nan); bad=nsw=0
def snap(b):
    cfg,ago=conf(b); n=2*b; q=cum(n)-cum(n-ago); wa=abs(q)//ago*(1 if q>=0 else -1); i,j=bisect.bisect_left(ix,tk-V),bisect.bisect_right(ix,tk+V)
    return [p/2**96,tk,L,wa,float(wrote),*cfg,ago,j-i]+[float(t) for t in ix[i:j]]+[float(net[t]) for t in ix[i:j]]
by=collections.defaultdict(list)
for e in z['ev']: by[e[0]].append(e)
for b in range(S-1000,E):
    es=by.get(b,()); nd=need.get(b); wrote=False; cand=None; got=False; hs=any(e[2]==0 for e in es)
    if b==S: 
        L=sum(net[t] for t in ix[:bisect.bisect_right(ix,tk)])
    if nd and nd[2]==0: rec[nd[0],nd[1],2]=snap(b)   # end of the previous block
    if nd and not hs: cand=snap(b)
    for e in es:
        if e[2]==0:
            if nd and nd[2]==0 and not got: rec[nd]=snap(b); got=True
            if tk is not None and tk!=e[4]: wrote=True
            p,tk=e[3],e[4]
            if b>=S:
                nsw+=1; M=sum(net[t] for t in ix[:bisect.bisect_right(ix,tk)]) if nsw%200==0 else e[5]; bad+=M!=e[5]; L=e[5]
            if nd and nd[2]==1: rec[nd]=snap(b)
        else:
            lo,hi,a=e[3],e[4],e[5]*e[2]
            if a==0: continue
            if tk is not None and lo<=tk<hi: wrote=True
            if b>=S:
                add(lo,a); add(hi,-a)
                if lo<=tk<hi: L+=a
                if nd and not hs:
                    if L<cand[2]: cand=snap(b)
    if nd and not hs: rec[nd]=cand
    if tk is not None: close(b,tk)
    if b>=S: pend[b-S]=2*log(p/2**96)+L12
assert len(rec)==168*150 and bad==0
out=[float(E-S),*pend,*ex]
for h in range(168):
    for k in range(50):
        for q in(0,1,2): out+=[float(x) for x in rec[h,k,q]]
np.array(out,dtype='<f8').tofile(OUT); print(WEEK,POOL,'swaps',nsw,'liquidity checks failed',bad,'floats',len(out),'first-place fee flag set',sum(rec[h,k,0][4] for h in range(168) for k in range(50)),flush=True)
