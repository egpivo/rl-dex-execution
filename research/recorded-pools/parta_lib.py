"""Trades of Part A and the three frozen forecasts of the cost of the second trade, one minute later."""
import json,os,pickle,numpy as np
from parta_fit import *; from weeks import weeks,HERE
KINDS={'uniswap':('0xd0b5',None),'slipstream_old':('0xb2cc',False),'slipstream_new':('0xb2cc',True)}
def load(D,SET,pool,new):
    """Main sample: the exchange price stayed within 2 bps in the ten seconds before the trade."""
    P=json.load(open(f'{D}/params_{SET}.json')); r=[]
    for w in weeks(SET):
        if new is not None and P[w]['new_contract']!=new: continue
        X=np.log(np.load(f'{D}/px_{w}.npy')); T0=-2*(P[w]['S']-1000)+60-1
        for t in pickle.load(open(f'{D}/a_{w}_{pool}.pkl','rb'))['trades']:
            k=2*t['b']+T0
            if np.ptp((X[k-10:k+1]-X[k])*1e4)<2: r.append({**t,'week':w,'tau':5. if pool=='0xd0b5' else [s for c,s in P[w]['changes'] if c<t['b']][-1]['cfg'][0]/100})
    return r
def arr(r): return np.array([t['g0'] for t in r]),np.array([t['J'] for t in r]),np.array([[t['G'][h] for h in H] for t in r]),np.array([t['b']//43200 for t in r]),np.array([t['week'] for t in r])
def errors(r,kind,C,N):
    """Predicted minus real cost (bps) under each reaction. estimated: gap cut to the fee, then fading; new Slipstream contract: immediate arbitrage, as in Part B."""
    g0,J,G,day,wk=arr(r); m,a=N[kind]['m'][4],N[kind]['a'][4]; ph=C['reaction']['phi_per_block']; im=m+a*g0; tau=np.array([t['tau'] for t in r])
    gap={'none':im+J,'immediate':im,'estimated':im if kind=='slipstream_new' else np.minimum(g0+J,tau)*ph['uniswap' if kind=='uniswap' else 'slipstream_contract_before_2026-04-03']**30}
    def c(t,book,x): S=t['S30']+np.log(1e12); return cost(book,S+t['s']*x/1e4,S,t['s'],t['x'],.0005)
    real=np.array([c(t,t['late'],G[i,4]) for i,t in enumerate(r)]); return {k:np.array([c(t,t['book'],v[i]) for i,t in enumerate(r)])-real for k,v in gap.items()}
