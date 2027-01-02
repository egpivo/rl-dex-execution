"""Dry run against the reviewed results on the estimation weeks. Usage: verify_est.py RES.bin V3_DIR
1. every run equals version 3 for the same rule, order by order; 2. the report's statistics give the published cross-fitted table."""
import sys,json,numpy as np; from evaluate import weekly,days,cvar
F,V=sys.argv[1:3]; J=json.load(open('jobs.json')); X=np.fromfile(F,'<f4').reshape(len(J),2016,14); bad=n=0; mx=0
def rd(f,nf): j=[l.rstrip('\n').split('\t') for l in open(f+'.jobs')]; return {tuple(a[:3])+(a[4],):i for i,a in enumerate(j)},np.memmap(f,'<f4','r').reshape(len(j),2016,nf)
R={('prev',.02):'prev',('seen',.02):'seen',('prev2',.02):'prev2',('blind',.02):'blind',('prev',.2):'gas'}; R={k:rd(f'{V}/fz_{v}.bin',1) for k,v in R.items()}; M={'none':'lam0','immediate':'immediate','estimated':'lam1'}
def nm(r,p): return 'Equal' if r=='equal' else f'Twap({p})' if r=='twap' else ('Lin' if r=='linear' else 'Quad')+f'({p!r})'
for i,j in enumerate(J):
    if j['reaction'] not in M: continue
    ix,Y=R[j['decides_on'],j['gas_usd']]; d=np.abs(Y[ix[M[j['reaction']],str(j['size_bps']),j['place'],nm(j['rule'],j['parameter'])]][:,0]-X[i,:,0]); n+=1; mx=max(mx,d.max()); bad+=d.max()>1e-4
print('runs compared order by order',n,'different',bad,'largest difference %.1e bps'%mx)
ix,Y=rd(f'{V}/full.bin',14); wk=np.repeat(np.arange(6),336); W=['2025-05-05','2025-07-14','2025-09-08','2025-12-08','2026-03-09','2026-06-08']; PUB={(25,'first'):(1.15,1.40),(25,'last'):(1.19,.59),(100,'first'):(1.64,.50),(100,'last'):(1.85,-.19)}
for (s,p),t in PUB.items():
    z={}
    for r in('Q','L','E'):
        o=np.empty(2016)
        for w in range(6):
            c=[i for k,i in ix.items() if k[:3]==(f'cf_{W[w]}',str(s),p) and k[3][0]==r]; A=np.asarray(Y[c[0]:c[-1]+1,:,0],float); b=A[:,wk!=w].mean(1).argmin(); o[wk==w]=A[b][wk==w]
        z[r]=o
    for r,v in zip('LE',t): w,m,a,b=weekly(z[r]-z['Q']); assert abs(m-v)<.0051,(m,v); print(s,p,{'L':'linear','E':'equal'}[r],'%.2f [%.2f, %.2f]'%(m,a,b),'days',days(z[r]-z['Q']).round(2))
print('published table reproduced')
