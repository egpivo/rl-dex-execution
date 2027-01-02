"""The weeks. When the test was run, this file also refused the test weeks until the frozen files had been checked; that lock is left out here."""
import os,json,hashlib
EST=['2025-05-05','2025-07-14','2025-09-08','2025-12-08','2026-03-09','2026-06-08']
MAIN=['2025-06-16','2025-10-13','2026-01-12','2026-02-09','2026-04-20']; EXTRA=['2026-05-11','2026-05-25']
HERE=os.path.dirname(os.path.abspath(__file__))
def weeks(s):
    if s=='est': return EST
    assert s=='test',s
    return MAIN+EXTRA
DATA=os.environ.get('RLDEX_DATA','data')   # DATA/pool_events: recorded events; DATA/klines_1s: Binance candles; DATA/final-SET: working files
