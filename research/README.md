# Experiments and where the paper uses them

Each folder holds a protocol, a report, the scripts, and committed results. `results/data.sha256` lists the hashes of the large episode files, which are not in Git. "Owner" in these records is the author. The records were written as the work went on, so an early report can be superseded by a later one.

| Folder | Question | Evaluation seeds | In the paper |
|---|---|---|---|
| [baseline-audit](baseline-audit/) | What is the original evidence, and how far is it verified? | development only | Reproducibility appendix |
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
| [task011](task011/REPORT.md) | Does the rule hold when fees deter arbitrage? | 700,000-709,999 | Reversed fee direction (Table A18) |
| [task012](task012/README.md) | With free sizes, does linear urgency do better under those fees? | none; archived paths of Task 011 | Reversed fee direction (Table A19) |
| [revision-2026-12](revision-2026-12/) | Tables from the original results | original | Original comparison |
| [raw-data](raw-data/README.md) | Scripts that fetch paid or non-redistributable sources | none | Volatility and fee evidence |
| [figures](figures/make.py) | All figures | none | All figures |
