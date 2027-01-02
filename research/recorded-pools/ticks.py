"""Check D: compare rebuilt tick book with an archive node. Reads the whole tick bitmap, so ticks missing on either side show up."""
import json,sys,time,urllib.request
import concurrent.futures as cf; sig=dict(l.rsplit(' ',1) for l in open('sigs.txt').read().split('\n') if l)
US=['https://base.gateway.tenderly.co','https://mainnet.base.org','https://base.drpc.org']; MC='0xca11bde05977b3631167028862be2a173976ca11'
def rpc(m,p):
    for k in range(9):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(US[k%3],json.dumps({"jsonrpc":"2.0","id":1,"method":m,"params":p}).encode(),{"Content-Type":"application/json","User-Agent":"research-client"}),timeout=25))
            if 'result' in r: return r['result']
            e=r['error']
        except Exception as x: e=str(x)
        time.sleep(1+k/2)
    raise SystemExit(f'failed {e}')
w=lambda x:format(x%(1<<256),'064x')
def multi(to,datas,b):
    out=[]
    for i in range(0,len(datas),150):
        D=datas[i:i+150]; heads=[]; body=''; off=32*len(D)
        for d in D:
            n=len(d)//2; e=to.rjust(64,'0')+w(0)+w(96)+w(n)+d.ljust((n+31)//32*64,'0'); heads.append(w(off)); body+=e; off+=len(e)//2
        r=rpc('eth_call',[{'to':MC,'data':sig['aggregate3((address,bool,bytes)[])']+w(32)+w(len(D))+''.join(heads)+body},hex(b)])[2:]
        g=lambda p:int(r[p*2:p*2+64],16); base=g(0)+32
        for j in range(len(D)):
            q=base+g(base+32*j); assert g(q)==1; z=q+g(q+32); n=g(z); out.append(r[(z+32)*2:(z+32+n)*2])
    return out
sg=lambda x:x-(1<<256) if x>>255 else x
f=json.load(open(sys.argv[1])); pool=f['pool'][2:]; sp=100 if pool[:4]=='b2cc' else 10
for nm,b in(('start_book',47043725),('end_book',47346126)):
    mine={int(k):(int(a),int(c)) for k,(a,c) in f[nm].items()}
    ws=list(range(-(887272//sp>>8)-1,(887272//sp>>8)+1)); on=set()
    for x,r in zip(ws,multi(pool,[sig['tickBitmap(int16)'][2:]+w(x) for x in ws],b)):
        v=int(r,16); on|={((x<<8)+i)*sp for i in range(256) if v>>i&1}
    T=sorted(on); ch={t:(int(r[:64],16),sg(int(r[64:128],16))) for t,r in zip(T,multi(pool,[sig['ticks(int24)'][2:]+w(t) for t in T],b))}
    L=int(rpc('eth_call',[{'to':'0x'+pool,'data':sig['liquidity()']},hex(b)]),16)
    print(f['pool'][:8],nm,'block',b,'| chain ticks',len(on),'rebuilt',len(mine),'| only chain',len(on-set(mine)),'only rebuilt',len(set(mine)-on),'| exact gross and net',sum(mine.get(t)==ch[t] for t in on),'| chain liquidity',L,flush=True)
