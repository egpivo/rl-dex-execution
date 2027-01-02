# Experiments and where the paper uses them

Each folder holds a protocol, a report, the scripts, and committed results. `results/data.sha256` lists the hashes of the large episode files, which are not in Git. "Owner" in these records is the author. Table and equation numbers inside the records are those of earlier drafts: Tables A18 and A19 there are Tables S20 and S21 of the paper's supplement, and Eq. (13) in Task 015 is Eq. (17) of the paper. The records were written as the work went on, so an early report can be superseded by a later one.

| Folder | Question | Evaluation seeds | In the paper |
|---|---|---|---|
| [baseline-audit](baseline-audit/) | What is the original evidence, and how far is it verified? | development only | Design record and reproducibility (Section S15) |
| [task002](task002/REPORT.md) | Do the savings survive retraining, and where do they come from? | 500,000-509,999 | Retraining, cost components, all training runs |
| [task003](task003/REPORT.md) | Does a charge for inventory risk close the gap? | 520,000-529,999 | Proposition on price drift; inventory-aware rule |
| [task005a](task005a/REPORT.md) | Which form of the charge works? | 550,000-559,999 | Four forms of the charge |
| [task005b](task005b/REPORT.md) | Do frozen policies hold at higher and varying volatility? | 600,000-609,999 | Higher and varying volatility |
| [task005/onchain-fee](task005/onchain-fee/REPORT.md) | How does one real dynamic fee behave? | none | Comparison with reference data |
| [task006](task006/REPORT.md) | Do the networks beat the best one-parameter rule? | 560,000-569,999 | Networks against the rules |
| [task007](task007/REPORT.md) | How does the coefficient scale with order size? | 610,000-619,999, 630,000-639,999 | Completion cost; order size |
| [task008](task008/REPORT.md) | Does the rule hold in 17 market settings? | 650,000-659,999 | Market settings, first run |
| [task009](task009/REPORT.md) | And against sparse schedules and free trade sizes? | 660,000-669,999 | Main cost tables; market settings |
| [task010](task010/REPORT.md) | Do networks gain from wider action sets? | 670,000-679,999 | Networks with wider action sets |
| [task011](task011/REPORT.md) | Does the rule hold when fees deter arbitrage? | 700,000-709,999 | Reversed fee direction (Table S20) |
| [task012](task012/README.md) | With free sizes, does linear urgency do better under those fees? | none; archived paths of Task 011 | Reversed fee direction (Table S21) |
| [task014](task014/REPORT.md) | Does the ranking hold with historical outside prices? | 1,100,000-1,116,752 (2025-01 to 2026-11) | Historical outside prices |
| [task015](task015/REPORT.md), protocol A | Does the coefficient relation hold at other horizons? | 800,000-839,999 | Other horizons |
| [task015](task015/REPORT.md), protocol B | And with a fee of the observed form? | 750,000-759,999 | Comparison with reference data |
| [recorded-pools](recorded-pools/README.md) | Does the rule keep its lead on recorded pools? | none; weeks of data | Recorded pools |
| [revision-2026-12](revision-2026-12/) | Tables from the original results | original | Original comparison |
| [raw-data](raw-data/README.md) | Scripts that fetch paid or non-redistributable sources | none | Volatility and fee evidence |
| [figures](figures/make.py) | Figures from results; `bellman.py` draws Figure 2, which uses no data | none | All figures |

## What can be repeated

| Experiment | From public files |
|---|---|
| Rules in simulated markets (tasks 007 to 009, 011, 015) | Fully, with the committed coefficients |
| Networks | Evaluation of the published networks. Exact retraining of the original networks is not established |
| Historical outside prices (task014) | Analysis from the published episodes. A new run needs the price paths, which `paths.py` builds from Binance one-second candles |
| Recorded pools | The main comparisons from the published result file. A new run needs the pools' swap and liquidity events and Binance candles, which are not redistributed |
| Comparison with exchange quotes (Section S14 of the supplement) | Not from here: the quotes are licensed, and the code for part of that comparison is not public |
