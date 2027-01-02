# Code test on December 2023

Not a result. One month, five weeks, policies tuned and tested on the same month.

| Check | Outcome |
|---|---|
| Rust tests | 39 passed, including exact reproduction of simulated results and no use of later prices |
| Orders completed | All |
| Components against shortfall | Within 1e-8 |
| Network costs, bridge against rule runner | Within 1e-9, 13,374 episodes |
| Separate code, 100 blocks | 729 numbers, none differ |
| Separate code, five real weeks | 40 of 729 differ, all interval ends; too few weeks for the approximation |

`manifest.json` holds episode counts and hashes for all three periods. Price files are not stored here.
