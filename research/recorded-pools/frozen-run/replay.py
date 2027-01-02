"""Gate 1 full run: replay one pool for one week. Arithmetic identical to replay.py.
Usage: replay.py est|test WEEK POOL OUT_JSON. Every swap must be reproduced: amounts, price, tick, liquidity."""
import json, sys, time, bisect, collections, os, pickle
from math import log
import duckdb
from weeks import weeks
SET, WEEK, POOL, OUT = sys.argv[1:5]; SHIFT = 0; assert WEEK in weeks(SET)
ROOT = '/mnt/d/onchain-data/research_scratch/rl-dex-v3-feasibility/'
SP, FIX = {'0xb2cc': (100, None), '0xd0b5': (10, 500), '0x88e6': (10, 500), '0x8ad5': (60, 3000)}[POOL[:6]]
SLIP = FIX is None; ETH = WEEK == 'eth'
W = json.load(open(f'params_{SET}.json')); S, E = (25268964, 25319173) if ETH else (W[WEEK]['S'], W[WEEK]['E'])
Q96 = 1 << 96; M256 = (1 << 256) - 1; MIN, MAX = 4295128739, 1461446703485210103287273052203988822378723970342
K = [0xfffcb933bd6fad37aa2d162d1a594001, 0xfff97272373d413259a46990580e213a, 0xfff2e50f5f656932ef12357cf3c7fdcc, 0xffe5caca7e10e4e61c3624eaa0941cd0, 0xffcb9843d60f6159c9db58835c926644, 0xff973b41fa98c081472e6896dfb254c0, 0xff2ea16466c96a3843ec78b326b52861, 0xfe5dee046a99a2a811c461f1969c3053, 0xfcbe86c7900a88aedcffc83b479aa3a4, 0xf987a7253ac413176f2b074cf7815e54, 0xf3392b0822b70005940c7a398e4b70f3, 0xe7159475a2c29b7443b29c7fa6e889d9, 0xd097f3bdfd2022b8845ad8f792aa5825, 0xa9f746462d870fdf8a65dc1f90e061e5, 0x70d869a156d2a1b890bb3df62baf32f7, 0x31be135f97d08fd981231505542fcfa6, 0x9aa508b5b7a84e1c677de54f3e99bc9, 0x5d6af8dedb81196699c329225ee604, 0x2216e584f5fa1ea926041bedfe98, 0x48a170391f7dc42444e8fa2]
memo = {}
def ratio(t):
    r = memo.get(t)
    if r is None:
        a = abs(t); x = 1 << 128
        for i, k in enumerate(K):
            if a >> i & 1: x = x * k >> 128
        if t > 0: x = M256 // x
        r = memo[t] = (x >> 32) + (1 if x & 0xffffffff else 0)
    return r
def tick_at(p):
    t = int(2 * log(p / Q96) / log(1.0001))
    while ratio(t) > p: t -= 1
    while ratio(t + 1) <= p: t += 1
    return t
up = lambda a, b: -(-a // b)
def d0(a, b, L, r):
    if a > b: a, b = b, a
    n = (L << 96) * (b - a)
    return up(up(n, b), a) if r else n // b // a
def d1(a, b, L, r):
    n = L * abs(b - a)
    return up(n, Q96) if r else n // Q96
def next_in(p, L, x, z):
    if z: return p if x == 0 else up((L << 96) * p, (L << 96) + x * p)
    return p + (x << 96) // L
def next_out(p, L, x, z):
    if z: return p - up(x << 96, L)
    d = (L << 96) - x * p
    return up((L << 96) * p, d) if d > 0 else None
def step(p, tg, L, rem, fee):
    z = p >= tg
    if rem >= 0:
        net = rem * (1000000 - fee) // 1000000
        i = d0(tg, p, L, True) if z else d1(p, tg, L, True)
        n = tg if net >= i else next_in(p, L, net, z)
    else:
        o = d1(tg, p, L, False) if z else d0(p, tg, L, False)
        n = tg if -rem >= o else next_out(p, L, -rem, z)
        if n is None: return None
    hit = n == tg; ex = rem >= 0
    if z: i = i if hit and ex else d0(n, p, L, True); o = o if hit and not ex else d1(n, p, L, False)
    else: i = i if hit and ex else d1(p, n, L, True); o = o if hit and not ex else d0(p, n, L, False)
    if not ex and o > -rem: o = -rem
    f = rem - i if ex and n != tg else up(i * fee, 1000000 - fee)
    return n, i, o, f
class Pool:
    def __init__(s): s.net = {}; s.gross = {}; s.ix = []; s.p = s.tick = None; s.L = 0
    def liq(s, lo, hi, am):
        for t, sg in ((lo, 1), (hi, -1)):
            g = s.gross.get(t, 0); h = g + am
            if g == 0 and h: bisect.insort(s.ix, t)
            if g and h == 0: s.ix.pop(bisect.bisect_left(s.ix, t))
            s.gross[t] = h; s.net[t] = s.net.get(t, 0) + sg * am
        if s.tick is not None and lo <= s.tick < hi: s.L += am
    def nxt(s, t, z):   # next initialized tick within one bitmap word
        c = t // SP
        if z:
            b = (c >> 8 << 8) * SP; i = bisect.bisect_right(s.ix, c * SP) - 1
            return (s.ix[i], True) if i >= 0 and s.ix[i] >= b else (b, False)
        c += 1; b = ((c >> 8 << 8) + 255) * SP; i = bisect.bisect_left(s.ix, c * SP)
        return (s.ix[i], True) if i < len(s.ix) and s.ix[i] <= b else (b, False)
    def swap(s, z, rem, lim, fee):
        p, t, L = s.p, s.tick, s.L; I = O = 0; x = 0; ex = rem > 0
        for _ in range(5000):
            if rem == 0 or p == lim: break
            q, ini = s.nxt(t, z); q = max(-887272, min(887272, q)); a = p; r = ratio(q)
            tg = lim if (r < lim if z else r > lim) else r
            u = step(p, tg, L, rem, fee) if L or True else None
            if u is None: return None
            p, i, o, f = u; I += i + f; O += o; rem = rem - i - f if ex else rem + o
            if p == r:
                if ini: L += -s.net[q] if z else s.net[q]; x += 1
                t = q - 1 if z else q
            elif p != a: t = tick_at(p)
        return p, t, L, I, O, x

c = duckdb.connect(); B = Pool(); t0 = time.time(); WARM = 1000
if ETH:
    M = sorted(pickle.load(open(ROOT + POOL + '.pkl', 'rb')), key=lambda x: x[:2]); bk = collections.Counter()
    for b, l, e, d in M:
        if e != 'Swap' and b < S:
            a = int(d['amount']) * (1 if e == 'Mint' else -1); bk[int(d['tickLower']), int(d['tickUpper'])] += a
    rows = [(lo, hi, a) for (lo, hi), a in bk.items()]
    ev = [(e, b, l, '', d) for b, l, e, d in M if S - WARM <= b < E]
else:
    k = sorted(v['S'] for v in W.values()).index(S)
    rows = [(lo, hi, int(a)) for lo, hi, a in c.execute(f"select lo,hi,sum(case when ev='Mint' then amt::decimal(38,0) else -amt::decimal(38,0) end)::varchar from read_parquet('{ROOT}final-{SET}/net/*.parquet') where pool='{POOL}' and bk<={k} group by all").fetchall()]
    ev = [(e, b, l, h, json.loads(d)) for e, b, l, h, d in c.execute(f"select e,b,l,any_value(h),any_value(d) from read_parquet('{ROOT}final-{SET}/ev/*.parquet') where p='{POOL}' and b>={S - WARM} and b<{E} group by e,b,l order by b,l").fetchall()]
for lo, hi, a in rows:
    if a: B.liq(lo, hi, a)
start_book = {t: (B.gross[t], B.net[t]) for t in B.ix}
def conf(b, l):
    w = W[WEEK]; x = [s for c, s in w['changes'] if c < b][-1]
    assert x['ago'][0] <= 2 * WARM; return (list(x['cfg']) + [0, 0])[:5], x['ago'][0]
T = []; C = []; V = []
def cum(x):
    i = bisect.bisect_right(T, x) - 1
    return C[i] + V[i] * (x - T[i])
def close(b, tk):
    if V and V[-1] == tk: return
    C.append(C[-1] + V[-1] * (2 * b - T[-1]) if V else 0); T.append(2 * b); V.append(tk)
def dyn(b, l, tk, wrote):
    (base, cap, sc, on, ini), ago = conf(b, l)
    if on and not wrote: return ini or base
    n = 2 * b; q = cum(n) - cum(n - ago); w = abs(q) // ago * (1 if q >= 0 else -1)
    return min(base + abs(tk - w) * sc // 1000000, cap)
R = collections.Counter(); fails = []; fees = collections.Counter(); fv = collections.Counter(); last = None; tk = None; wrote = False; big = [0, 0]; vol = 0
# place in the block: per hour [blocks, free last, free share random, fee last, fee random] over blocks with a swap
H = collections.defaultdict(lambda: [0, 0, 0.0, 0.0, 0.0]); slots = []; lastl = 0; wr_noswap = 0
def end_block(b):
    global slots, wr_noswap
    if SLIP and not SHIFT and b >= S:
        fe = dyn(b, 1 << 30, tk, wrote); n = len(slots)
        if n:
            h = H[(b - S) // 1800]; z = slots + [(wrote, fe)]
            h[0] += 1; h[1] += not wrote; h[2] += sum(not w for w, _ in z) / (n + 1); h[3] += fe; h[4] += sum(f for _, f in z) / (n + 1)
        elif wrote: wr_noswap += 1
    slots = []
for e, b, l, h, d in ev:
    if last is not None and b != last:
        if tk is not None: end_block(last); close(last, tk)
        wrote = False
    last = b
    if e != 'Swap':
        a = int(d['amount'])
        if a == 0: continue
        lo, hi = int(d['tickLower']), int(d['tickUpper'])
        if tk is not None and lo <= tk < hi: wrote = True
        if b >= S: B.liq(lo, hi, a if e == 'Mint' else -a)
        continue
    p1, t1, L1 = int(d['sqrtPriceX96']), int(d['tick']), int(d['liquidity']); a0, a1 = int(d['amount0']), int(d['amount1'])
    if b < S or B.p is None:
        if b >= S: R['first_swap_used_as_start'] += 1
        if tk is not None and tk != t1: wrote = True
        tk = t1; B.p, B.tick = p1, t1; B.L = sum(B.net[t] for t in B.ix[:bisect.bisect_right(B.ix, t1)])
        continue
    z = a0 > 0 or a1 < 0 if a0 != a1 else p1 < B.p
    I, O = (a0, -a1) if z else (a1, -a0)
    base_fee = dyn(b, l, B.tick, wrote) if SLIP else FIX; fee = base_fee + SHIFT
    slots.append((wrote, base_fee)); far = MIN + 1 if z else MAX - 1
    def attempt(fee):
        for nm, rem, lim in (('input', I, far), ('output', -O, far), ('limit', 1 << 200, p1)):
            if rem == 0 or nm == 'limit' and (p1 > B.p if z else p1 < B.p): continue
            u = B.swap(z, rem, lim, fee)
            if u and u[0] == p1 and u[1] == t1 and u[3] == I and u[4] == O: return nm, u
        return None
    g = attempt(fee); usd = abs(a0 if ETH else a1) / 1e6; vol += usd; fv[fee] += usd
    R['swaps'] += 1; fees[fee] += 1
    if usd > 1000: big[0] += 1; big[1] += g is not None
    if g:
        R[g[0]] += 1; R['crossed'] += g[1][5] > 0; B.p, B.tick, B.L = g[1][:3]
    else:
        alt = None
        if SLIP and not SHIFT and len(fails) < 200:
            for f in range(0, 1001):
                if attempt(f): alt = f; break
        fails.append({'block': b, 'log': l, 'tx': h, 'usd': round(usd, 2), 'fee_rule': fee, 'fee_that_fits': alt, 'wrote': wrote, 'liq_ok': None})
        B.p, B.tick = p1, t1; B.L = sum(B.net[t] for t in B.ix[:bisect.bisect_right(B.ix, t1)])
    ok = B.L == L1; R['liq_ok'] += ok
    if not g: fails[-1]['liq_ok'] = ok
    if tk != t1: wrote = True
    tk = t1
if tk is not None: end_block(last)
res = {'week': WEEK, 'pool': POOL, 'fee_shift': SHIFT, 'blocks': E - S, 'counts': dict(R), 'n_fail': len(fails), 'over_1000_usd': big, 'volume_usd_m': vol / 1e6, 'n_fees': len(fees), 'usd_by_fee': {k: round(v) for k, v in fv.items()}, 'swaps_by_fee': dict(fees), 'hours': {k: v for k, v in H.items()}, 'written_without_swap': wr_noswap, 'seconds': round(time.time() - t0), 'fails': fails[:200]}
json.dump({**res, 'start_block': S - 1, 'end_block': E - 1, 'start_book': {str(k): [str(x) for x in v] for k, v in start_book.items()}, 'end_book': {str(t): [str(B.gross[t]), str(B.net[t])] for t in B.ix}}, open(OUT, 'w'))
print(WEEK, POOL[:6], 'shift', SHIFT, dict(R), 'fail', len(fails), 'over $1000', big, 'vol $m', round(vol / 1e6, 1), 'fees', len(fees), 's', res['seconds']); [print('  ', f) for f in fails[:3]] if not SHIFT else None
