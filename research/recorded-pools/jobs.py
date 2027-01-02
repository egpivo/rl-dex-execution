"""Turns the frozen coefficients into the list of runs. Usage: jobs.py est|test DATA. Writes weeks.txt, jobs.txt, jobs.json. Chooses nothing."""
import sys,json
from weeks import *
SET,D=sys.argv[1:3]; C=json.load(open(os.path.join(HERE,'FREEZE_CANDIDATE.json'))); W=json.load(open(f'{D}/params_{SET}.json')); ph=C['reaction']['phi_per_block']; PU,PS=ph['uniswap'],ph['slipstream_contract_before_2026-04-03']
with open('weeks.txt','w') as f:
    for w in weeks(SET): x=W[w]; f.write(' '.join([w,str(x['S']),str(int(x['new_contract'])),*[f"{c}:{s['cfg'][0]/100!r}" for c,s in x['changes']]])+'\n')
R=[]
for r in C['coefficients']:
    k={a:r[a] for a in('decides_on','gas_usd','goal','reaction','size_bps','place')}; lam,pu,ps={'none':(0,PU,PS),'immediate':(1,0,0),'estimated':(1,PU,PS)}[r['reaction']]; V=[(k,lam,pu,ps)]
    if r['reaction']=='estimated' and r['decides_on']=='prev' and r['gas_usd']==.02: V.append(({**k,'reaction':'lambda 0.75'},.75,PU,PS))
    for k2,l,a,b in V:
        for rule,p in(('quadratic',r['quadratic']),('linear',r['linear']),('equal',0),('twap',r['twap_purchases'])): R.append({**k2,'rule':rule,'parameter':p,'line':f"{r['decides_on']} {r['gas_usd']} {l} {a!r} {b!r} {r['size_bps']} {r['place']} {rule} {p!r}"})
open('jobs.txt','w').writelines(r['line']+'\n' for r in R); json.dump(R,open('jobs.json','w'),indent=0); print(len(R),'runs',len(weeks(SET)),'weeks')
