"""Download the pool Swap events used by ../task005/onchain-fee/fee_rule.py from a Base JSON-RPC node.

  RPC_URL=https://... uv run --with duckdb python fetch_base_swaps.py DATA_ROOT [--weeks 2025-09-08 ...] [--step 500]

Free public data, but six weeks need an archive endpoint with generous eth_getLogs limits; a provider may bill for them.
Block times follow from the block number (genesis time plus 2 seconds per block). Finished weeks are skipped on a re-run.
"""
import argparse, datetime as D, json, os, time, urllib.error, urllib.request
from pathlib import Path

POOLS = ["0xb2cc224c1c9fee385f8ad6a55b4d94e92359dc59", "0xd0b53d9277642d899df5c87a3966a349a798f224"]  # Slipstream; Uniswap v3 500 ppm
WEEKS = ["2025-05-05", "2025-07-14", "2025-09-08", "2025-12-08", "2026-03-09", "2026-06-08"]
SWAP = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"
GENESIS = 1686789347


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for k in range(7):
        try:
            req = urllib.request.Request(os.environ["RPC_URL"], body, {"Content-Type": "application/json", "User-Agent": "fetch-base-swaps"})
            r = json.load(urllib.request.urlopen(req, timeout=60))
            if "result" in r:
                return r["result"]
            err = r["error"]
        except (urllib.error.URLError, TimeoutError) as e:
            err = e
        time.sleep(2 ** k / 2)
    raise SystemExit(f"{method} failed: {err}")


def rows(b0, b1, step):
    while b0 <= b1:
        e = min(b0 + step - 1, b1)
        for l in rpc("eth_getLogs", [{"address": POOLS, "topics": [SWAP], "fromBlock": hex(b0), "toBlock": hex(e)}]):
            w = [int(l["data"][i:i + 64], 16) for i in range(2, 2 + 5 * 64, 64)]
            s = lambda x: x - (1 << 256) if x >> 255 else x
            n = int(l["blockNumber"], 16)
            yield {"pool_address": l["address"].lower(), "block_number": n, "block_timestamp": GENESIS + 2 * n, "transaction_index": int(l["transactionIndex"], 16), "log_index": int(l["logIndex"], 16),
                   "decoded_json": json.dumps({"amount0": str(s(w[0])), "amount1": str(s(w[1])), "sqrtPriceX96": str(w[2]), "liquidity": str(w[3]), "tick": s(w[4])})}
        b0 = e + 1


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("root", type=Path)
    a.add_argument("--weeks", nargs="+", default=WEEKS)
    a.add_argument("--step", type=int, default=500)
    a.add_argument("--seconds", type=int, default=7 * 86400, help="length after each week's start; shorten it for a test")
    a = a.parse_args()
    import duckdb
    for b in (1, 30_000_000):
        assert int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16) == GENESIS + 2 * b, "not Base, or block times are not 2 seconds"
    for wk in a.weeks:
        t0 = int(D.datetime.fromisoformat(wk + "T00:00:00+00:00").timestamp())
        base = a.root / "base/raw/pool_events/chain_id=8453/event=Swap"
        done = a.root / f"{wk}.done"
        if done.exists():
            continue
        tmp, n = a.root / f"{wk}.jsonl", 0
        a.root.mkdir(parents=True, exist_ok=True)
        with tmp.open("w") as f:  # one hour earlier, for the ten-minute average at the start
            for r in rows((t0 - 3600 - GENESIS + 1) // 2, (t0 + a.seconds - GENESIS - 1) // 2, a.step):
                f.write(json.dumps(r) + "\n")
                n += 1
        con = duckdb.connect()
        con.execute(f"create table s as select * from read_json('{tmp}', columns={{pool_address:'varchar', block_number:'bigint', block_timestamp:'bigint', transaction_index:'bigint', log_index:'bigint', decoded_json:'varchar'}})")
        for y, m in con.execute("select distinct year(to_timestamp(block_timestamp) at time zone 'UTC'), month(to_timestamp(block_timestamp) at time zone 'UTC') from s").fetchall():
            d = base / f"year={y}/month={m:02d}"
            d.mkdir(parents=True, exist_ok=True)
            con.execute(f"copy (select * from s where year(to_timestamp(block_timestamp) at time zone 'UTC')={y} and month(to_timestamp(block_timestamp) at time zone 'UTC')={m}) to '{d}/week-{wk}.parquet' (format parquet)")
        tmp.unlink()
        done.write_text(f"{n} swaps\n")
        print(wk, n, "swaps", flush=True)
