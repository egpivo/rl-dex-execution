# The seven programs as frozen

These are the exact files that were frozen on 2027-01-01, before the test weeks were opened, and that ran the test. Their hashes are in [FREEZE_SHA256SUMS](../FREEZE_SHA256SUMS). They are kept as a record and are not meant to be run from here: they contain the folders of the original machines, and `weeks.py` needs an authorization file that is not published.

The other 16 files in that list were not changed and are in the [parent folder](../). To check all 23, run this there:

```bash
while read -r h f; do p="frozen-run/$f"; [ -e "$p" ] || p="$f"; echo "$h  $p"; done < FREEZE_SHA256SUMS | shasum -a 256 -c
```

## What differs in the runnable versions

| File | Change in the parent folder |
|---|---|
| `extract.py`, `export.py`, `trades.py`, `replay.py` | Fixed data folders replaced by `RLDEX_DATA`, with the import this needs |
| `data.sh` | The same for one folder; a comment shortened |
| `weeks.py` | `RLDEX_DATA` added. The lock is left out: it refused the test weeks without the author's authorization and unless all 23 files had their frozen hashes |
| `run.sh` | `cargo` is found through the search path. On the tuning weeks only, the refitted recovery model is compared with `PARTA_FREEZE.json` to within 1e-9 instead of byte by byte, because last digits can differ between machines. The test weeks do not use this line |

No coefficient, selection, cost formula, or evaluation step differs.
