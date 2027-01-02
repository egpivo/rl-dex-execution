"""Part A, frozen numbers for the forecast of the second trade: average drift m(h) and fading a(h) of the old gap, from the six estimation weeks (main sample).
Same regressions as in THRESHOLD_MODEL.md. Usage: parta_freeze.py DATA_EST OUT.json"""
import sys,json; from parta_lib import *
if __name__=='__main__':
    D=sys.argv[1]; o={}
    for k,(pool,new) in KINDS.items():
        r=load(D,'est',pool,new); g0,J,G,day,wk=arr(r); f=fit(g0,J,G); cv=curve(f['c'],f['phi']); N=nuisance(g0,J,G,cv); o[k]={'trades':len(r),'m':N[0].tolist(),'a':N[1].tolist()}; print(k,len(r),'m(1 min) %.3f a(1 min) %.3f'%(N[0][4],N[1][4]))
    json.dump(o,open(sys.argv[2],'w'),indent=1)
