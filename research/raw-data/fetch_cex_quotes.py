"""Download best bid/ask quotes from CoinAPI Flat Files and write the two inputs of ../task005b/recompute_e1.py.

  COINAPI_KEY=... uv run --with duckdb python fetch_cex_quotes.py OUTDIR [--venue bybit|okx] [--start 2023-12-31] [--end 2026-08-05] [--dry-run]

Writes OUTDIR/<venue>_bbo.parquet and OUTDIR/<venue>_coverage.parquet. PAID: you need your own CoinAPI account, and the
download is billed to it. --dry-run lists the files and their total size and downloads nothing. Raw files are kept, so an
interrupted run resumes. The quotes are the vendor's and are not redistributed here.
"""
import argparse, datetime as D, gzip, os, time, urllib.error, urllib.parse, urllib.request, zlib, xml.etree.ElementTree as ET
from pathlib import Path

URL = "https://s3.flatfiles.coinapi.io/coinapi/"
VENUE = {"bybit": "BYBITSPOT", "okx": "OKEX"}
HOURLY = D.date(2026, 6, 9)  # daily files before this date, hourly files from it on


def get(url):
    for k in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": os.environ["COINAPI_KEY"]}), timeout=300)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or k == 5:
                raise SystemExit(f"HTTP {e.code} for {url}") from None
        except urllib.error.URLError:
            if k == 5:
                raise
        time.sleep(2 ** k)


def listing(prefix):
    root = ET.fromstring(get(URL + "?" + urllib.parse.urlencode({"prefix": prefix})).read())
    tag = lambda e: e.tag.rsplit("}", 1)[-1]
    if any(tag(e) == "IsTruncated" and e.text == "true" for e in root):
        raise SystemExit(f"truncated listing for {prefix}")
    return [{tag(x): x.text for x in e} for e in root if tag(e) == "Contents"]


def readable(p):
    try:
        with gzip.open(p) as f:
            while f.read(1 << 24):
                pass
        return True
    except (OSError, EOFError, zlib.error):
        print(f"{p.name}: damaged file, day left out", flush=True)  # the vendor's Bybit file for 2024-11-17 is one
        return False


def to_parquet(files, out):
    """files: [(day, path)]. Quotes with ISO timestamps cut to microseconds, and one coverage row per day."""
    import duckdb
    bad = {d for d, p in files if not readable(p)}
    files = [(d, p) for d, p in files if d not in bad]
    con = duckdb.connect()
    con.execute("set preserve_insertion_order=false")
    con.execute("create table f(path varchar, date_utc varchar)")
    con.executemany("insert into f values (?, ?)", [(str(p), str(d)) for d, p in files])
    cut = lambda c: f"regexp_extract({c}, '^([0-9-]+T[0-9:]+([.][0-9]{{1,6}})?)', 1) || 'Z'"
    con.execute(f"""create view q as select f.date_utc, {cut('time_exchange')} time_exchange, {cut('time_coinapi')} time_received,
        try_cast(bid_px as double) bid_px, try_cast(ask_px as double) ask_px
        from read_csv({[str(p) for _, p in files]}, delim=';', header=true, all_varchar=true, filename=true, union_by_name=true) r join f on r.filename = f.path
        where try_cast(bid_px as double) is not null and try_cast(ask_px as double) is not null""")
    con.execute(f"copy (select time_exchange, time_received, bid_px, ask_px from q) to '{out}_bbo.parquet' (format parquet, compression zstd)")
    con.execute(f"""copy (select '{out.name}' exchange_id, date_utc, count(*) quote_count, count(*) filter (bid_px > ask_px) = 0 qa_pass
        from q group by date_utc order by date_utc) to '{out}_coverage.parquet' (format parquet)""")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("out", type=Path)
    a.add_argument("--venue", choices=VENUE, default="bybit")
    a.add_argument("--start", type=D.date.fromisoformat, default=D.date(2023, 12, 31), help="one day early: the first minute of 2024 needs the last quote before it")
    a.add_argument("--end", type=D.date.fromisoformat, default=D.date(2026, 8, 5))
    a.add_argument("--dry-run", action="store_true")
    a = a.parse_args()
    ex, raw = VENUE[a.venue], a.out / "raw" / a.venue
    raw.mkdir(parents=True, exist_ok=True)
    files, size, d = [], 0, a.start
    while d <= a.end:
        for part in [f"{d:%Y%m%d}{h:02d}" for h in range(24)] if d >= HOURLY else [f"{d:%Y%m%d}"]:
            hit = [o for o in listing(f"T-QUOTES/D-{part}/E-{ex}/") if f"+SC-{ex}_SPOT_ETH_USDC+" in o["Key"] and o["Key"].endswith(".csv.gz")]
            if len(hit) != 1:
                print(f"{part}: {len(hit)} files", flush=True)
                continue
            p, n = raw / f"{part}.csv.gz", int(hit[0]["Size"])
            size += n
            if not a.dry_run and not (p.exists() and p.stat().st_size == n):
                tmp = p.with_suffix(".part")
                with get(URL + urllib.parse.quote(hit[0]["Key"])) as r, tmp.open("wb") as f:
                    while b := r.read(1 << 20):
                        f.write(b)
                assert tmp.stat().st_size == n, f"short download: {part}"
                tmp.replace(p)
            files.append((d, p))
        d += D.timedelta(1)
    print(f"{len(files)} files, {size / 1e9:.2f} GB compressed")
    if not a.dry_run:
        to_parquet(files, a.out / a.venue)
