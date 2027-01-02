"""Block range of each week and every change of Slipstream's fee settings inside it, read on chain. Usage: week_params.py est|test
'changes': [c, state]: the state holds for blocks after c (c = -1: from the start)."""
import sys,json,datetime as D,concurrent.futures as cf
from weeks import *
exec(open('ticks.py').read().split('f=json.load')[0])
P='b2cc224c1c9fee385f8ad6a55b4d94e92359dc59'; G=1686789347; words=lambda x:[int(x[i:i+64],16) for i in range(0,len(x),64)]; ad=lambda x:x[-40:]
def st(b):
    f=ad(rpc('eth_call',[{'to':'0x'+P,'data':sig['factory()']},hex(b)])); m=ad(rpc('eth_call',[{'to':'0x'+f,'data':sig['swapFeeModule()']},hex(b)]))
    q=[sig['dynamicFeeConfig(address)'][2:]+P.rjust(64,'0')]+[sig[s][2:] for s in('secondsAgo()','defaultScalingFactor()','defaultFeeCap()')]
    r=[words(x) for x in multi(m,q,b)]; return {'module':m,'cfg':r[0],'ago':r[1],'dscale':r[2],'dcap':r[3]}
def wk(d):
    t=int(D.datetime.fromisoformat(d+'T00:00:00+00:00').timestamp()); S=-(-(t-G)//2); E=-(-(t+604800-G)//2)
    g=[*range(S-1001,E-1,3600),E-1]; v=dict(zip(g,cf.ThreadPoolExecutor(4).map(st,g))); ch=[[-1,v[g[0]]]]   # every two hours; a change undone within two hours would be missed here and show up as failed swaps in replay.py
    def split(a,z):   # all changes between a and z that the ends can show
        if v[a]==v[z]: return
        if z-a==1: ch.append([z,v[z]]); return
        m=(a+z)//2; v[m]=st(m); split(a,m); split(m,z)
    for a,z in zip(g,g[1:]): split(a,z)
    for _,s in ch: assert s['cfg'][0]>0 and s['module']==ch[0][1]['module'],'fee contract changes inside the week'
    new=len(ch[0][1]['cfg'])>3; assert new==(d>'2026-04-03'),'unexpected fee contract'; return d,{'S':S,'E':E,'new_contract':new,'changes':ch}
if __name__=='__main__':
    R=dict(map(wk,weeks(sys.argv[1]))); json.dump(R,open(f'params_{sys.argv[1]}.json','w'),indent=1)
    for d,r in R.items(): print(d,r['S'],r['E'],'new contract' if r['new_contract'] else 'old contract',[(c,s['cfg'],s['ago']) for c,s in r['changes']])
