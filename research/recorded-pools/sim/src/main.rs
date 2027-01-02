//! Final runs of Part B: frozen rules only, weeks and fees from a file. The episode is the same code as version 3.
//! Execution rules on two replayed Base pools under three assumptions about how the market reacts to our own trades.
//! Version 3, after the independent review: decisions on the previous block (prev), wider coefficient grids, own move in the fee average also for the last place,
//! threshold of March 2026 follows the fee change inside the week. Before that, version 2: many reaction models in one run, strength of recovery lambda, exact split of the cost, stricter information.
//! Usage: final DATA_DIR OUT WEEKS JOBS
//! WEEKS, one per line: name first_block new_contract(0|1) then CHANGE:THRESHOLD_BPS...   (threshold holds for blocks after CHANGE)
//! JOBS, one per line: mode gas lambda phi_uni phi_slip size_bps first|last rule parameter   (phi = 0: immediate arbitrage; new contract: always immediate)
use std::{fs, io::Write};
const STEPS: usize = 50; const UNITS: usize = 400; const L12: f64 = 27.631021115928547; const TB: f64 = 9.999500033330834e-5;
#[derive(Clone)]
struct Snap { sp: f64, l: f64, w: f64, wrote: bool, cfg: [f64; 5], ago: f64, t: Vec<f64>, n: Vec<f64> }   // t: sqrt prices of ticks
struct Pool { pend: Vec<f64>, ex: Vec<f64>, s: Vec<Snap> }
struct Week { p: [Pool; 2], s: i64, new: bool, thr: Vec<(i64, f64)> }
#[derive(Clone, Copy)] struct Model { lam: f64, phi: [f64; 2] }
const NF: usize = 14; const Q: usize = 3;
#[derive(Clone, Copy)]
struct Cur<'a> { s: &'a Snap, sp: f64, i: usize, l: f64, fee: f64 }   // i: first tick above sp
fn load(f: &str) -> Pool {
    let b = fs::read(f).expect(f); let v: Vec<f64> = b.chunks_exact(8).map(|c| f64::from_le_bytes(c.try_into().unwrap())).collect();
    let n = v[0] as usize; let (pend, ex) = (v[1..1 + n].to_vec(), v[1 + n..1 + 2 * n].to_vec()); let mut i = 1 + 2 * n; let mut s = vec![];
    while i < v.len() {
        let m = v[i + 11] as usize; let q = i + 12;
        s.push(Snap { sp: v[i], l: v[i + 2], w: v[i + 3], wrote: v[i + 4] > 0., cfg: v[i + 5..i + 10].try_into().unwrap(), ago: v[i + 10],
            t: v[q..q + m].iter().map(|t| (t * TB / 2.).exp()).collect(), n: v[q + m..q + 2 * m].to_vec() });
        i = q + 2 * m;
    }
    assert_eq!(s.len(), 168 * 50 * Q); Pool { pend, ex, s }
}
impl<'a> Cur<'a> {
    fn new(s: &'a Snap, o: f64, om: f64) -> Self {   // pool price moved by our own part o; om: mean of o over the fee's averaging window
        let i = s.t.partition_point(|x| *x <= s.sp); let mut c = Cur { s, sp: s.sp, i, l: s.l, fee: 0. }; c.to(s.sp * (o / 2.).exp());
        let [base, cap, sc, on, ini] = s.cfg;
        let f = if on > 0. && !s.wrote { if ini > 0. { ini } else { base } } else if sc == 0. { base } else {
            let tick = (2. * c.sp.ln() / TB + 1e-9).floor(); (base + ((tick - s.w - om / TB).abs() * sc / 1e6).floor()).min(cap) };
        c.fee = f / 1e6; c
    }
    fn to(&mut self, x: f64) {
        while self.i < self.s.t.len() && self.s.t[self.i] <= x { self.l += self.s.n[self.i]; self.i += 1 }
        while self.i > 0 && self.s.t[self.i - 1] > x { self.i -= 1; self.l -= self.s.n[self.i] }
        self.sp = x;
    }
    /// Trade q WETH (raw units); returns USDC paid (buy) or received (sale), raw units.
    fn take(&mut self, q: f64, buy: bool) -> f64 {
        if q <= 0. { return 0. }
        if buy {
            let (mut r, mut u) = (q, 0.);
            loop {
                let l = self.l.max(1.); let g = if self.i < self.s.t.len() { self.s.t[self.i] } else { f64::INFINITY };
                let m = l * (1. / self.sp - 1. / g);
                if r < m || g.is_infinite() { let n = 1. / (1. / self.sp - r / l); assert!(n > 0. && n.is_finite(), "book exhausted"); u += l * (n - self.sp); self.sp = n; break }
                u += l * (g - self.sp); r -= m; self.sp = g; self.l += self.s.n[self.i]; self.i += 1;
            }
            u / (1. - self.fee)
        } else {
            let (mut r, mut u) = (q * (1. - self.fee), 0.);
            loop {
                let l = self.l.max(1.); let g = if self.i > 0 { self.s.t[self.i - 1] } else { 0. };
                let m = if g > 0. { l * (1. / g - 1. / self.sp) } else { f64::INFINITY };
                if r < m { let n = 1. / (1. / self.sp + r / l); u += l * (self.sp - n); self.sp = n; break }
                u += l * (self.sp - g); r -= m; self.sp = g; self.i -= 1; self.l -= self.s.n[self.i];
            }
            u
        }
    }
    fn depth(&self, d: f64, buy: bool) -> f64 {   // WETH that moves the price by d (log), before fees
        let (mut c, mut q) = (*self, 0.); let x = self.sp * (if buy { d / 2. } else { -d / 2. }).exp();
        loop {
            let l = c.l.max(1.);
            if buy { let g = if c.i < c.s.t.len() { c.s.t[c.i].min(x) } else { x }; q += l * (1. / c.sp - 1. / g); c.sp = g; if g >= x { return q } c.l += c.s.n[c.i]; c.i += 1 }
            else { let g = if c.i > 0 { c.s.t[c.i - 1].max(x) } else { x }; q += l * (1. / g - 1. / c.sp); c.sp = g; if g <= x { return q } c.i -= 1; c.l -= c.s.n[c.i] }
        }
    }
}
#[derive(Clone, Copy, PartialEq, Debug)]
enum Rule { Equal, Twap(usize), Lin(f64), Quad(f64) }
/// Cheapest way to trade n units for the n that minimizes cost + charge (or for n fixed). Returns units per pool.
fn choose(c: [Cur; 2], unit: f64, s: f64, buy: bool, rem: usize, gas: f64, fixed: Option<usize>, charge: &dyn Fn(usize) -> f64) -> [usize; 2] {
    let sg = if buy { 1. } else { -1. }; let mut z = c; let mut sc = c; let mut nx = [0., 0.];
    for i in 0..2 { nx[i] = sg * (z[i].take(unit, buy) - unit * s) }
    let (mut m, mut mc) = ([0usize; 2], 0.); let mut single = [0., 0.]; let mut best = (if fixed.is_some() { f64::INFINITY } else { charge(rem) }, [0, 0]);
    for n in 1..=fixed.unwrap_or(rem) {
        let j = (nx[1] < nx[0]) as usize; mc += nx[j]; m[j] += 1; nx[j] = sg * (z[j].take(unit, buy) - unit * s);
        for i in 0..2 { single[i] += sg * (sc[i].take(unit, buy) - unit * s) }
        if fixed.map_or(true, |f| f == n) {
            let u = if fixed.is_some() { 0. } else { charge(rem - n) };
            for (v, a) in [(mc + gas * ((m[0] > 0) as u8 + (m[1] > 0) as u8) as f64, m), (single[0] + gas, [n, 0]), (single[1] + gas, [0, n])] { if v + u < best.0 { best = (v + u, a) } }
            if fixed.is_none() && n < rem && nx[0].min(nx[1]) > u - charge(rem - n - 1) && mc + u > best.0 + 2. * gas { break }
        }
    }
    best.1
}
/// Returns cost and its parts (bps of the order): cost, market move, existing gap, own earlier moves, impact, fee, gas; trades, mean share left,
/// last-step share, peak own move, sum of squared slices, least active liquidity met / recorded, share traded at the first step.
fn episode(wk: &Week, m: &Model, h: usize, buy: bool, size: f64, last: bool, mode: u8, gas: f64, rule: Rule) -> [f64; NF] {
    let p = &wk.p; let b0 = 1800 * h; let sg = if buy { 1. } else { -1. }; let gas = gas * 1e6; let price = |b: usize| (p[0].ex[b] - L12).exp();
    let s0 = price(b0); let snap = |i: usize, k: usize, q: usize| &p[i].s[(h * 50 + k) * Q + q];
    let q: f64 = (0..2).map(|i| Cur::new(snap(i, 0, 0), 0., 0.).depth(size, buy)).sum(); let unit = q / UNITS as f64;
    let (mut v, mut all) = ([0f64; 2], [0f64; 2]);   // v: own part in the estimated model, all: sum of own moves
    let mut hist = [vec![], vec![]]; let mut done = b0; let own = |v: &[f64; 2], all: &[f64; 2]| [0, 1].map(|i| (1. - m.lam) * all[i] + m.lam * v[i]);
    let adv = |v: &mut [f64; 2], all: &[f64; 2], hist: &mut [Vec<f64>; 2], done: &mut usize, to: usize| { while *done < to { for i in 0..2 {
        let t = if i == 0 { 5. } else { wk.thr.iter().rev().find(|c| c.0 < wk.s + *done as i64).unwrap().1 } / 1e4; let f = if i == 1 && wk.new { 0. } else { m.phi[i] };
        if f == 0. { v[i] = 0. } else { let g = p[i].pend[*done] - p[i].ex[*done]; v[i] = v[i].clamp((-t - g).min(0.), (t - g).max(0.)) * f } }
        let o = own(v, all); for i in 0..2 { hist[i].push(o[i]) } *done += 1 } };
    let om = |i: usize, hist: &[Vec<f64>; 2], ago: f64| { let n = (ago / 2.) as usize; let v = &hist[i]; v[v.len().saturating_sub(n)..].iter().sum::<f64>() / n as f64 };
    let mut rem = UNITS as f64; let mut r = [0f64; NF]; r[12] = 1.; let mut k_tw = 0;
    for k in 0..STEPS {
        let b = b0 + 30 * k; adv(&mut v, &all, &mut hist, &mut done, b); let o = own(&v, &all); let st = price(b); let ell = (STEPS - 1 - k) as f64;
                let now = [0, 1].map(|i| { let s = snap(i, k, 0); Cur::new(s, o[i], om(i, &hist, s.ago)) });
        let view = if mode > 0 { [0, 1].map(|i| { let s = snap(i, k, 2); Cur::new(s, o[i], om(i, &hist, s.ago)) }) } else { now };
        // exchange price the rule uses: of the block (seen), one or two blocks earlier (prev, prev2), or the middle of the two pools (blind)
        let sv = match mode { 0 => st, 1 => price(b.max(1) - 1), 2 => price(b.max(2) - 2), _ => (view[0].sp.powi(2) + view[1].sp.powi(2)) / 2. };
        let fin = k == STEPS - 1; let ru = rem.round() as usize;
        let n: [f64; 2] = if fin { choose(view, unit * rem / 400., sv, buy, 400, gas, Some(400), &|_| 0.).map(|x| x as f64 * rem / 400.) }
        else { match rule {
            Rule::Equal => choose(view, unit, sv, buy, ru, gas, Some(8), &|_| 0.).map(|x| x as f64),
            Rule::Twap(m) => if k_tw < m && k == k_tw * STEPS / m {
                let want = (1. / (m - k_tw) as f64).min(0.5); let f = if want <= 0.1 + 1e-12 { 0.1 } else if want <= 0.25 { 0.25 } else { 0.5 }; k_tw += 1; let x = rem * f;
                let c = [0, 1].map(|i| { let mut c = view[i]; sg * c.take(x * unit, buy) }); if c[0] <= c[1] { [x, 0.] } else { [0., x] } } else { [0., 0.] },
            Rule::Lin(a) => choose(view, unit, sv, buy, ru, gas, None, &|r| a / 1e4 * q * sv * (r as f64 / UNITS as f64) / ell).map(|x| x as f64),
            Rule::Quad(a) => choose(view, unit, sv, buy, ru, gas, None, &|r| a / 1e4 * q * sv * (r as f64 / UNITS as f64).powi(2) / ell).map(|x| x as f64),
        } };
        if last { adv(&mut v, &all, &mut hist, &mut done, b + 2) } let o = own(&v, &all);
        for i in 0..2 { if n[i] > 0. {
            let s = snap(i, k, last as usize); let mut c = if last { Cur::new(s, o[i], om(i, &hist, s.ago)) } else { now[i] };
            r[12] = r[12].min(c.l / s.l.max(1.)); let a = c.sp; let x = n[i] * unit; let mut z = c; z.fee = 0.; let u0 = z.take(x, buy); let u = c.take(x, buy);
            r[1] += sg * x * (st - s0); r[2] += sg * x * (s.sp * s.sp - st); r[3] += sg * x * (a * a - s.sp * s.sp); r[4] += sg * (u0 - x * a * a); r[5] += sg * (u - u0); r[6] += gas; r[0] += sg * u + gas;
            let j = 2. * (c.sp / a).ln(); v[i] += j; all[i] += j; r[7] += 1.;
        } }
        let o = own(&v, &all); for i in 0..2 { r[10] = r[10].max(o[i].abs() * 1e4) }
        if !last { for i in 0..2 { hist[i].push(o[i]) } done = b + 1 } else { for i in 0..2 { *hist[i].last_mut().unwrap() = o[i] } }
        let x = (n[0] + n[1]) / UNITS as f64; r[11] += x * x; if k == 0 { r[13] = x } rem -= n[0] + n[1]; if !fin { r[8] += rem / UNITS as f64 / STEPS as f64 } else { r[9] = x }
    }
    r[0] -= sg * q * s0; for i in 0..7 { r[i] *= 1e4 / (q * s0) } r
}
fn main() {
    let a: Vec<String> = std::env::args().collect(); let rd = |f: &str| fs::read_to_string(f).expect(f);
    let wk: Vec<Week> = rd(&a[3]).lines().map(|l| { let f: Vec<&str> = l.split_whitespace().collect(); let thr = f[3..].iter().map(|x| { let (c, t) = x.split_once(':').unwrap(); (c.parse().unwrap(), t.parse().unwrap()) }).collect();
        Week { p: ["0xd0b5", "0xb2cc"].map(|p| load(&format!("{}/st_{}_{p}.bin", a[1], f[0]))), s: f[1].parse().unwrap(), new: f[2] == "1", thr } }).collect();
    let jobs: Vec<(u8, f64, Model, f64, bool, Rule)> = rd(&a[4]).lines().map(|l| { let f: Vec<&str> = l.split_whitespace().collect(); let x = |i: usize| f[i].parse::<f64>().unwrap();
        (["seen", "prev", "prev2", "blind"].iter().position(|m| *m == f[0]).unwrap() as u8, x(1), Model { lam: x(2), phi: [x(3), x(4)] }, x(5) / 1e4, match f[6] { "first" => false, "last" => true, _ => panic!() },
         match f[7] { "equal" => Rule::Equal, "twap" => Rule::Twap(f[8].parse().unwrap()), "linear" => Rule::Lin(x(8)), "quadratic" => Rule::Quad(x(8)), _ => panic!() }) }).collect();
    let next = std::sync::atomic::AtomicUsize::new(0); let res = std::sync::Mutex::new(vec![vec![]; jobs.len()]);
    std::thread::scope(|t| for _ in 0..10 { t.spawn(|| loop {
        let j = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if j >= jobs.len() { break } let (mode, gas, m, sz, last, r) = &jobs[j]; let mut v = vec![];
        for w in &wk { for h in 0..168 { for buy in [true, false] { let c = episode(w, m, h, buy, *sz, *last, *mode, *gas, *r); assert!(c.iter().all(|x| x.is_finite())); v.extend(c.iter().map(|x| *x as f32)) } } }
        res.lock().unwrap()[j] = v;
    }); });
    let mut f = std::io::BufWriter::new(fs::File::create(&a[2]).unwrap()); for v in res.lock().unwrap().iter() { for x in v { f.write_all(&x.to_le_bytes()).unwrap() } }
    println!("DONE {} configurations x {} orders", jobs.len(), wk.len() * 336);
}
