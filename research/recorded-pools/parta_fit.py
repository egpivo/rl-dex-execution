"""Part A, step 2: fit G(t+h) = m(h) + a(h) G(t-) + r(h) J, r(h) = c + (1-c) phi^h. Profile search over phi, everything else by least squares."""
import numpy as np
H=np.array([1,2,5,15,30,150,450]); PH=np.concatenate([np.linspace(0,.9,46),1-np.geomspace(.1,1e-4,60)])
def prep(g0,J,G):
    """Remove m(h) and a(h)*g0 (same regressors at each h). Returns moments needed by the search."""
    Z=np.column_stack([np.ones_like(g0),g0]); P=lambda y:y-Z@np.linalg.lstsq(Z,y,rcond=None)[0]
    j=P(J); Y=np.column_stack([P(G[:,k]) for k in range(len(H))]); jj=j@j; free=(j@Y)/jj
    s2=((Y-np.outer(j,free))**2).sum(0)/(len(J)-3); return jj,free,s2
def curve(c,phi): return c+(1-c)*phi**H
def fit(g0,J,G):
    jj,free,s2=prep(g0,J,G); w=jj/s2; best=(np.inf,)
    obj=np.empty(len(PH)); cs=np.empty(len(PH))
    for i,p in enumerate(PH):
        u=1-p**H; v=free-p**H; c=np.clip((w*u*v).sum()/(w*u*u).sum(),0,1); cs[i]=c; obj[i]=(w*(free-curve(c,p))**2).sum()
    k=obj.argmin(); return {'c':cs[k],'phi':PH[k],'obj':obj[k],'free':free,'se':np.sqrt(s2/jj),'profile':(cs,obj)}
def nuisance(g0,J,G,r):
    """m(h), a(h) given the curve"""
    Z=np.column_stack([np.ones_like(g0),g0]); return np.linalg.lstsq(Z,G-np.outer(J,r),rcond=None)[0]
def boot(day,g0,J,G,n=400,seed=1):
    R=np.random.default_rng(seed); u=np.unique(day); I=[np.flatnonzero(day==d) for d in u]; o=[]
    for _ in range(n):
        i=np.concatenate([I[k] for k in R.integers(0,len(u),len(u))]); f=fit(g0[i],J[i],G[i]); o.append((f['c'],f['phi'],*curve(f['c'],f['phi'])))
    return np.array(o)
# second-trade cost on a book given as ticks, net liquidity and liquidity below the first tick
def cost(book,lp,S,s,x,fee):
    """bps over S (log exchange price, same units as lp) of trading x WETH, s=+1 buy; lp = log price in USDC/WETH"""
    T,N,L=book; k=np.log(1e12); q=np.exp((lp-k)/2); lt=(lp-k)/np.log(1.0001); i=int(np.searchsorted(T,lt,'right')); L=L+sum(N[:i])
    need=x*1e18*(1-fee if s<0 else 1); y=0.; n=len(T)
    while need>0:
        if s>0:
            e=np.exp(T[i]*np.log(1.0001)/2) if i<n else None
            if L<=0:
                if e is None: return np.nan
                q=e; L+=N[i]; i+=1; continue
            full=L*(1/q-1/e) if e else np.inf
            if need<full: q1=1/(1/q-need/L); y+=L*(q1-q); need=0
            else: y+=L*(e-q); need-=full; q=e; L+=N[i]; i+=1
        else:
            e=np.exp(T[i-1]*np.log(1.0001)/2) if i>0 else None
            if L<=0:
                if e is None: return np.nan
                i-=1; L-=N[i]; q=e; continue
            full=L*(1/e-1/q) if e else np.inf
            if need<full: q1=1/(1/q+need/L); y+=L*(q-q1); need=0
            else: y+=L*(q-e); need-=full; q=e; i-=1; L-=N[i]
    if s>0: y/=1-fee
    return s*(y*1e12/(x*1e18*np.exp(S))-1)*1e4
