"""The report on the test weeks (or, as a dry run, on the estimation weeks). Chooses nothing. Usage: evaluate.py est|test DATA RES.bin"""
import sys,json,numpy as np
from weeks import *; from parta_lib import load,errors,arr,KINDS
T975={1:12.706,2:4.303,3:3.182,4:2.776,5:2.571,6:2.447}; RULES=('quadratic','linear','equal','twap'); CELLS=[(s,p) for s in(25,100) for p in('first','last')]
FIELDS=('cost','market move','existing gap','own earlier moves','impact','fee','gas','trades','mean share left','share in last step','peak own move bps','sum of squared slices','least liquidity met / recorded','first slice')
def cvar(x): n=max(1,int(round(len(x)*.05))); return np.partition(x,-n)[-n:].mean()
def weekly(d): w=d.reshape(-1,336).mean(1); h=T975[len(w)-1]*w.std(ddof=1)/len(w)**.5 if len(w)>1 else np.nan; return w,w.mean(),w.mean()-h,w.mean()+h
def days(d,n=10000,seed=2027): z=d.reshape(-1,48).mean(1); k=np.random.default_rng(seed).integers(0,len(z),(n,len(z))); return np.percentile(z[k].mean(1),[2.5,97.5])
def main():
    SET,D,F=sys.argv[1:4]; W=weeks(SET); J=json.load(open('jobs.json')); X=np.fromfile(F,'<f4').reshape(len(J),len(W),336,14).astype(float); ix={(j['decides_on'],j['gas_usd'],j['goal'],j['reaction'],j['size_bps'],j['place'],j['rule']):i for i,j in enumerate(J)}
    C=json.load(open(os.path.join(HERE,'FREEZE_CANDIDATE.json'))); N=json.load(open(os.path.join(HERE,'PARTA_FREEZE.json')))
    get=lambda g,c,r,goal='mean',re='estimated',mode='prev',gas=.02: X[ix[(mode,gas,goal,re,*c,r)]][g].reshape(-1,14)
    main_=list(range(len(W))) if SET=='est' else [W.index(w) for w in MAIN]; groups={'MAIN':main_}
    if SET=='test': groups['WITHOUT 2026-04-20 (descriptive)']=[i for i in main_ if W[i]!='2026-04-20']; groups.update({'EXTRA '+w:[W.index(w)] for w in EXTRA})
    def line(g,c,r,**k): d=get(g,c,r,**k)[:,0]-get(g,c,'quadratic',**k)[:,0]; w,m,a,b=weekly(d); q=days(d); return d,w,m,a,b,f"{r:7s} {c[0]:>3d} {c[1]:5s} {m:+.2f}  weekly t [{a:.2f}, {b:.2f}]  days [{q[0]:.2f}, {q[1]:.2f}]  weeks "+' '.join(f'{v:+.2f}' for v in w)+f"  positive {(w>0).sum()}/{len(w)}  tail {cvar(get(g,c,r,**k)[:,0])-cvar(get(g,c,'quadratic',**k)[:,0]):+.1f}"
    print('WEEKS',W,'' if SET=='test' else '\nDRY RUN: coefficients were chosen on these weeks','\n\nDATA: every swap replayed from the events; exchange prices'); P=json.load(open(f'{D}/params_{SET}.json'))
    for w in W:
        o=[json.load(open(f'{D}/replay_{w}_{p}.json')) for p in('0xd0b5','0xb2cc')]; q=json.load(open(f'{D}/px_{w}.gaps.json')); assert all(x['week']==w for x in o)
        print('  ',w,' '.join(f"{n}: {x['counts']['swaps']} swaps, {x['n_fail']} not reproduced (${sum(f['usd'] for f in x['fails']):.0f} in the first 200), liquidity equal in {x['counts']['liq_ok']};" for n,x in zip(('Uniswap','Slipstream'),o)),f"seconds without a candle: ETHUSDT {q['ETHUSDT']}, USDCUSDT {q['USDCUSDT']} of {q['seconds']}; new contract {P[w]['new_contract']}, fee changes {len(P[w]['changes'])-1}")
    print('\nPART A: cost of the second trade after one minute, predicted minus real (bps)'); err={}
    for k,(pool,new) in KINDS.items():
        r=load(D,SET,pool,new); r=[t for t in r if t['week'] in [W[i] for i in main_]]
        if len(r)<2: print(' ',k,'no trades'); continue
        day=arr(r)[3]; u=np.unique(day); K=np.random.default_rng(2027).integers(0,len(u),(2000,len(u))); cnt=np.array([(day==x).sum() for x in u]); J_=arr(r)[1]
        for nm,e in errors(r,k,C,N).items():
            ok=np.isfinite(e); z=np.array([np.nansum(e[day==x]) for x in u]); ci=np.percentile(z[K].sum(1)/cnt[K].sum(1),[2.5,97.5]); err[k,nm]=(e[ok].mean(),ok.sum())
            print(f"  {k:15s} {nm:10s} n {ok.sum()} (failed {(~ok).sum()}) mean {e[ok].mean():+.2f} [{ci[0]:.2f}, {ci[1]:.2f}] MAE {np.abs(e[ok]).mean():.2f} RMSE {(e[ok]**2).mean()**.5:.2f} | moves 1-3 bps: mean {e[ok&(J_<3)].mean():+.2f} MAE {np.abs(e[ok&(J_<3)]).mean():.2f} | 3 bps and more: mean {e[ok&(J_>=3)].mean():+.2f} MAE {np.abs(e[ok&(J_>=3)]).mean():.2f}")
    sl=[(err[k,'estimated']) for k in('slipstream_old','slipstream_new') if (k,'estimated') in err]; eu=abs(err['uniswap','estimated'][0]); es=abs(sum(m*n for m,n in sl)/sum(n for _,n in sl)); thr=max(eu,es); print(f'  error used in the stability criterion: {thr:.3f} bps (Uniswap {eu:.3f}, Slipstream {es:.3f})')
    for gn,g in groups.items():
        print(f'\n=== {gn}: {[W[i] for i in g]}')
        for goal in('mean','mean-tail'):
            print(f"{'MAIN COMPARISONS' if goal=='mean' else 'TUNED FOR MEAN AND TAIL'}: other rule minus quadratic, bps")
            for r in RULES[1:]:
                L=[line(g,c,r,goal=goal) for c in CELLS]; [print('  ',x[5]) for x in L]
                if goal=='mean' and r!='twap' and gn=='MAIN' and SET=='test': print(f"   -> {r}: {'CONFIRMED' if all(x[3]>0 for x in L) else 'NOT CONFIRMED (not evidence that there is no gain)'}")
            print('   mean cost / CVaR95'); [print('   ',c[0],c[1],' '.join(f'{r} {get(g,c,r,goal=goal)[:,0].mean():.2f} / {cvar(get(g,c,r,goal=goal)[:,0]):.1f}' for r in RULES)) for c in CELLS]
    g=main_; S=lambda c,r,goal,mode:[(get(g,c,r,goal,re,mode)[:,0]-get(g,c,'quadratic',goal,re,mode)[:,0]).mean() for re in('none','immediate','estimated')]
    print('\nSTABILITY CRITERION: same sign under no, immediate and estimated reaction, and every difference above the error')
    for r in RULES[1:]:
        for goal in('mean','mean-tail'):
            v={}
            for mode in('seen','prev'):
                Z=[S(c,r,goal,mode) for c in CELLS]; v[mode]=all(len({x>0 for x in z})==1 and min(map(abs,z))>thr for z in Z); print(f"   {r:7s} {goal:9s} {mode:4s} "+' | '.join(f'{c[0]} {c[1]} '+' '.join(f'{x:+.2f}' for x in z) for c,z in zip(CELLS,Z))+f"  {'pass' if v[mode] else 'fail'}")
            print(f"   -> {r} {goal}: {'STABLE' if all(v.values()) else 'NOT STABLE'}")
    for t,k in(('GAS $0.20',{'gas':.2}),('EXCHANGE PRICE ONE BLOCK OLDER',{'mode':'prev2'}),('NO EXCHANGE PRICE',{'mode':'blind'}),('MOMENT OF THE TRADE (version 1)',{'mode':'seen'}),('IMMEDIATE ARBITRAGE',{'re':'immediate'}),('NO REACTION',{'re':'none'}),('EXPLORATORY: recovery strength 0.75, frozen coefficients',{'re':'lambda 0.75'})):
        for goal in('mean','mean-tail'): print(f'\n{t}, tuned for {goal}'); [print('  ',line(g,c,r,goal=goal,**k)[5]) for r in RULES[1:] for c in CELLS]
    print('\nCOST SPLIT AND TRADING PATTERN, estimated reaction; share of orders moving a pool by more than twice the target size; share with a trade that starts where under 5% of the recorded active liquidity is left')
    for goal in('mean','mean-tail'):
        for c in CELLS:
            for r in RULES: x=get(g,c,r,goal); print(f'   {goal:9s} {c[0]:>3d} {c[1]:5s} {r:9s} '+' '.join(f'{n} {v:.2f};' for n,v in zip(FIELDS[:10],x.mean(0)))+f' moved >2x {(x[:,10]>2*c[0]).mean():.3f} thin {(x[:,12]<.05).mean():.3f}')
    assert np.isfinite(X).all(); print(f'\nOrders: {len(g)*336} per cell in the main weeks; every hour has a state and a price (the programs stop otherwise)')
if __name__=='__main__': main()
