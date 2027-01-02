"""paths.py ZIPDIR OUTDIR: one-minute outside prices per episode from Binance ETHUSDT one-second candles. Rules: PROTOCOL.md.

Writes {dev,tune,eval}_paths.csv (seed,p0..p51), {dev,tune,eval}_index.csv (seed,start_utc,week) and manifest.json.
"""
import csv, datetime as dt, hashlib, io, json, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

UTC = dt.timezone.utc
SETS = {"dev": ("2023-12", "2023-12", 1_200_000), "tune": ("2024-01", "2024-12", 1_000_000), "eval": ("2025-01", "2026-11", 1_100_000)}
STEPS = 52  # prices per episode, one minute apart


def months(a, b):
    y, m = map(int, a.split("-"))
    while f"{y}-{m:02d}" <= b:
        yield f"{y}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def load(z):
    """second -> close and number of trades, NaN where the candle is absent"""
    y, m = map(int, z.stem[-7:].split("-"))
    t0 = int(dt.datetime(y, m, 1, tzinfo=UTC).timestamp()); t1 = int(dt.datetime(y + m // 12, m % 12 + 1, 1, tzinfo=UTC).timestamp())
    raw = z.read_bytes(); want = z.with_name(z.name + ".CHECKSUM").read_text().split()[0]
    assert hashlib.sha256(raw).hexdigest() == want, z.name
    with zipfile.ZipFile(io.BytesIO(raw)) as f:
        d = np.loadtxt(f.open(f.namelist()[0]), delimiter=",", usecols=(0, 4, 8))
    s = (d[:, 0] // (1_000_000 if d[0, 0] > 1e14 else 1000)).astype(np.int64) - t0
    assert (np.diff(s) > 0).all() and s[0] >= 0 and s[-1] < t1 - t0
    c, n = np.full(t1 - t0, np.nan), np.zeros(t1 - t0)
    c[s], n[s] = d[:, 1], d[:, 2]
    return t0, c, n, want


def month(z):
    """Episodes start on the hour. Price k is the close of the second that ends k minutes later."""
    t0, c, n, sha = load(z)
    rows, bad, absent = [], {"first_hour": 0, "missing_second": 0, "minute_without_trade": 0}, int(np.isnan(c).sum())
    for h in range(0, len(c), 3600):
        if h == 0:  # its first price lies in the previous file
            bad["first_hour"] += 1; continue
        w = slice(h - 60, h + 60 * (STEPS - 1))  # the minute before the start, then the episode
        if np.isnan(c[w]).any() or not (c[w] > 0).all():
            bad["missing_second"] += 1; continue
        if (n[w].reshape(-1, 60).sum(1) == 0).any():
            bad["minute_without_trade"] += 1; continue
        rows.append((t0 + h, c[h - 1:h + 60 * (STEPS - 1):60]))
    return z.name, sha, rows, bad, absent


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); man = {}
    for name, (a, b, base) in SETS.items():
        with ProcessPoolExecutor(6) as ex:
            z = list(ex.map(month, [src / f"ETHUSDT-1s-{m}.zip" for m in months(a, b)]))
        rows = [r for x in z for r in x[2]]; t = [r[0] for r in rows]
        assert all(q - p >= 3600 for p, q in zip(t, t[1:])) and all(len(r[1]) == STEPS for r in rows)
        origin = t[0] - t[0] % 86400
        with open(out / f"{name}_paths.csv", "w", newline="") as f, open(out / f"{name}_index.csv", "w", newline="") as g:
            w, v = csv.writer(f, lineterminator="\n"), csv.writer(g, lineterminator="\n")
            w.writerow(["seed", *[f"p{i}" for i in range(STEPS)]]); v.writerow(["seed", "start_utc", "week"])
            for i, (s, p) in enumerate(rows):
                w.writerow([base + i, *[repr(float(x)) for x in p]])
                v.writerow([base + i, dt.datetime.fromtimestamp(s, UTC).strftime("%FT%TZ"), (s - origin) // 604800])
        man[name] = {"episodes": len(rows), "seed_base": base, "weeks": len({(s - origin) // 604800 for s in t}),
                     "excluded": {k: sum(x[3][k] for x in z) for k in z[0][3]}, "seconds_without_candle": sum(x[4] for x in z),
                     "sha256": {q: hashlib.sha256((out / f"{name}_{q}.csv").read_bytes()).hexdigest() for q in ("paths", "index")},
                     "source_sha256": {x[0]: x[1] for x in z}}
    json.dump(man, open(out / "manifest.json", "w"), indent=1)
    print(json.dumps({k: {a: b for a, b in v.items() if a != "source_sha256"} for k, v in man.items()}, indent=1))
