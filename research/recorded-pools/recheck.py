"""Second computation of the main numbers from the raw result file, without evaluate.py. Usage: recheck.py res_test.bin jobs.json"""
import sys,json,struct,statistics as st
J=json.load(open(sys.argv[2])); raw=open(sys.argv[1],'rb').read(); NW,NO,NF=7,336,14
W=['2025-06-16','2025-10-13','2026-01-12','2026-02-09','2026-04-20','2026-05-11','2026-05-25']
assert len(raw)==4*len(J)*NW*NO*NF
def cost(i,w): o=4*NF*NO*(i*NW+w); return [struct.unpack_from('<f',raw,o+4*NF*k)[0] for k in range(NO)]
def find(**q): r=[i for i,j in enumerate(J) if all(j[k]==v for k,v in q.items())]; assert len(r)==1; return r[0]
def tail(x): x=sorted(x)[-round(.05*len(x)):]; return sum(x)/len(x)
for goal in('mean','mean-tail'):
    print('goal',goal)
    for s in(25,100):
        for p in('first','last'):
            C={r:[cost(find(decides_on='prev',gas_usd=.02,goal=goal,reaction='estimated',size_bps=s,place=p,rule=r),w) for w in range(NW)] for r in('quadratic','linear','equal','twap')}
            A={r:sum(C[r][:5],[]) for r in C}
            print(s,p,'mean/tail',' '.join(f"{r} {st.mean(a):.2f}/{tail(a):.1f} joint {.75*st.mean(a)+.25*tail(a):.2f};" for r,a in A.items()))
            for r in('linear','equal','twap'):
                d=[st.mean(C[r][w])-st.mean(C['quadratic'][w]) for w in range(NW)]; m=st.mean(d[:5]); h=2.776445*st.stdev(d[:5])/5**.5
                t=[tail(C[r][w])-tail(C['quadratic'][w]) for w in range(NW)]
                print('  ',r,f'{m:+.2f} [{m-h:.2f}, {m+h:.2f}]','weeks',' '.join(f'{x:+.2f}' for x in d),'| tail by week',' '.join(f'{x:+.1f}' for x in t))
