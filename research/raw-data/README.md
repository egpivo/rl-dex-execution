# Source data that is not redistributed

| Source | Used for | Cost | Script |
|---|---|---|---|
| CoinAPI Flat Files: best bid and ask, ETH/USDC spot, Bybit and OKX, 2024-01-01 to 2026-08-05 | Daily volatilities (`task005b`) | **Paid**, billed to your account. Run with `--dry-run` first to see the size | [fetch_cex_quotes.py](fetch_cex_quotes.py) |
| Base chain: Swap events of two ETH/USDC pools, six weeks | On-chain fee note (`task005/onchain-fee`) | Public data; needs an archive RPC endpoint, which may charge | [fetch_base_swaps.py](fetch_base_swaps.py) |

```bash
COINAPI_KEY=... uv run --with duckdb python research/raw-data/fetch_cex_quotes.py raw --venue bybit --dry-run
uv run --with duckdb --with numpy python research/task005b/recompute_e1.py raw/bybit_bbo.parquet raw/bybit_coverage.parquet out.csv

RPC_URL=https://... uv run --with duckdb python research/raw-data/fetch_base_swaps.py raw/swaps
uv run --with duckdb --with numpy python research/task005/onchain-fee/fee_rule.py raw/swaps out.json
```

The daily variances computed from the quotes are not redistributed either. The author's `out.csv` has SHA-256 `a3072e8c8f720d2e1bf7b0316d1811a6a7c663ec105c9077c63004d6e42237a4`; `../task005b/results/scenarios.json` gives its summary (885 valid days, root mean square volatility 0.6777).

Keys are read from the environment and never written to a file.

## What was checked (2026-12-30)

- **Quotes.** The conversion was run on vendor files already held, for seven days including one with hourly files. The daily variances equal the ones used in the paper on every day whose previous day was also loaded. The vendor's Bybit file for 2024-11-17 is damaged and that day is left out, as in the paper. The download step itself was not run again, because it is billed.
- **Swaps.** 62 minutes fetched from a public endpoint: 2,836 swaps, all fields equal to the extraction used here. The full six weeks were not fetched again.
