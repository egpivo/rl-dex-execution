# Commit map

This history was copied from the author's private development repository on 2026-12-30. Three files were left out of every commit, so all commit ids changed:

- `research/task005b/results/bybit_rv_recomputed.csv`: daily values derived from paid quotes, left out because the redistribution terms of the source data are not confirmed, not because of any problem with the results. See [research/raw-data](../research/raw-data/README.md) for how to rebuild them.
- `PROJECT.md` and `research/quantpedia-2027.md`: internal planning notes.

Order, dates, authors, and all other files are the same in every commit. Documents cite the new ids. Machine-written records (`results/environment.txt`, `results/manifest.json`) are unedited and hold the old ids; look them up here. Dates are those recorded by Git when the work was done.

| Private repository | This repository | Date | Subject |
|---|---|---|---|
| `61189bca668dfb350bfb285bb9ed9e5e32e83797` | `a3ae681bd9aae436bc6aae11ee581878ea5ec4bd` | 2026-12-29T17:49:17+08:00 | Bootstrap and baseline audit of the original RL execution system |
| `0601a039a1e2f7f449489c421137e5d0bd3229e0` | `2126ad29b836b93844347aad4ae53edf2640a63b` | 2026-12-29T17:57:02+08:00 | Import the original RL execution code from amm-lab@f37ee93 |
| `88cfaf503159c04d1cecd16df4f174d5eae57593` | `7a77680ed6d3f3825c304f1ad7724d527d67570e` | 2026-12-29T17:57:02+08:00 | Add revised-table numbers and update docs |
| `e8156045a5ffedb29917279c51a0a32eadf0f3a2` | `96d4142aff31e0c7ef6ed4314f734c4dac08b9e7` | 2026-12-29T19:32:53+08:00 | Task 002: freeze plan, runner, diagnostics and analysis before training |
| `babb6909b600bf7fbb12c9073010f796c24fb41a` | `1afbd3a919494ac60cf96ff94bf058dd0481f5e0` | 2026-12-29T19:33:42+08:00 | Task 002: record compute estimate before launch |
| `6305a2ab2bf19d64a873d92060f7249a875405f4` | `99d6f55aba5ec1010146e6fa27962b7e1dff8fac` | 2026-12-29T19:53:19+08:00 | Task 002: results, verification, figures and inventory-risk design |
| `4f3ad82ed46798899b7cd3f1c5e035c1c5216f63` | `4a012545d37e10058244476ee240274332d7ddab` | 2026-12-29T20:00:24+08:00 | Task 002: report, review corrections and updated project status |
| `d55b68d766416cc583d3844c9db848b11fb84fd8` | `4065024358964cd891ca6d1bfa3690880181c392` | 2026-12-29T20:25:42+08:00 | Task 003: protocol, risk-aware lookahead, tests and frozen analysis code |
| `9a283da96a49fcd0d424fd5b665b2c435256bfa8` | `65afcb940991fc1d839ba60f8489846dd7bbdd76` | 2026-12-29T20:27:24+08:00 | Task 003: freeze parameters chosen on validation paths 510,000-519,999 |
| `b7f18415b454dbea02172073d497f463abd2ff65` | `a47bb86531b7196d6fb8e31bad8a88c784f55beb` | 2026-12-29T20:30:59+08:00 | Task 003: fresh-path evaluation, theory audit and independent verification |
| `4a0cdeeea32bab47c7a618993c1a261b013f1481` | `436fb2184b5de8b94d62bb854fcb90a55676094e` | 2026-12-29T20:39:02+08:00 | Task 003: report, manifest, figures, table rows and checkpoint-selection feasibility |
| `557ab93347868cfbc15b2e20017e9e95c88c6606` | `a88ec3f0017a101532ddef2aea42fa884d5de95c` | 2026-12-29T21:12:34+08:00 | Task 005: protocols, inventory charge forms, volatility scenarios |
| `a6e941b34e64ad027f3231565309085a4d87fdbc` | `83c195b73f4621c449b7c36e85dcf4504b136c20` | 2026-12-29T21:13:28+08:00 | Task 005B: E1 daily volatility reproduced from raw quotes |
| `b6127ff4afc45c46e7c5190818f578380d6c5636` | `4fc4ee4f5b193d11677ab359f3bd85c1f1d243d2` | 2026-12-29T21:15:54+08:00 | Task 005A: extend the coarse grid, equally for every form |
| `df82b161660d904d8047d10491b52be3b98c3c89` | `ccf2910b10d7ca7469f0d57778fa4a42e01dcf29` | 2026-12-29T21:17:52+08:00 | Task 005A: frozen selection, before evaluation |
| `4a98b54bc6f9c9a15bf20b17f231b2b03e5564ab` | `f5d06641e1d02ccbc8639861e478081d34051632` | 2026-12-29T21:19:11+08:00 | Task 005A: results and report |
| `b50ea8b819251eb08419e7a9b2fa892954a5e780` | `2c34faa8ec298aaebe8af6e7e23d1d56c4fe31e8` | 2026-12-29T21:28:50+08:00 | Task 005: volatility stress results, decision memo, manuscript proposal |
| `d7aeb5ddd0fcc10d0f734dcd6f6557e1d2562b01` | `1a08e84fa7b0c2fa0a8e693b1a5fbf6690922288` | 2026-12-29T21:40:51+08:00 | Task 005: apply independent review, add manifests |
| `535c00deff8015f640c7ec277acfd2b4a23c0396` | `1fdd40fa67797b0e0427248497140c585b26fe4b` | 2026-12-29T21:45:48+08:00 | Task 005: descriptive evidence on a real price-responsive fee |
| `fa6fc0d9ee78c4e26b40d2fe08a67a0ae8975052` | `57cbf0609f9de08aa01d0f5383f5d832b396e353` | 2026-12-29T21:49:50+08:00 | Task 006: protocol, frozen networks against the best one-step rule |
| `e31685d8c37cdc10a6d14395ea8eecf74d4dfd24` | `5e685681d53a1968cc7362937e71c9a55370c19d` | 2026-12-29T21:55:24+08:00 | Task 006: networks against the best one-step rule, results |
| `4b4cf654e671b821b9d45825dcf0b33bf4453081` | `5e660eb3a4d4c0970cb173caa5fb2de921c21897` | 2026-12-29T22:01:38+08:00 | Task 006: generate manuscript tables and benchmark figure |
| `e12b65435d7359a471cfc06e757964ea5ef4f192` | `3932c4cab157b1ca725b0a7b4a38e4b024c5684f` | 2026-12-29T22:11:55+08:00 | Task 006: intervals against TWAP and the published rule |
| `17dd522475f0c972547d44dcc606f300c0c61491` | `8406ae6b2d0a7aa3f58192dad3a8b9c442a1bca0` | 2026-12-29T22:38:57+08:00 | Task 007: protocol and code for continuation cost, order size and volatility mixture |
| `44654656cbe6c8de7bb2e36ee20b3819a0925a55` | `7a8949edb45dd0c4c0d9de25253fec9e956f5c41` | 2026-12-29T22:42:38+08:00 | Task 007: freeze selection before evaluation |
| `7be949084a904cc28c2c01aed836c379361cffa4` | `0af1ee050fe61125e5da76772a3c511bc4aa405a` | 2026-12-29T23:19:31+08:00 | Task 007: results, report and manuscript plan |
| `64297ad50007dbb7fdff56c1e4559082ed9c35d5` | `b702c4531eb13b4a0ef5fca9083bb946c5df368a` | 2026-12-30T07:16:37+08:00 | Task 007: manuscript tables and figure; changelog |
| `f59b00dd66a765a31b1647883f4f3487bd412bea` | `7c758ba97404dfa917f9f6372625913f107ec28b` | 2026-12-30T08:45:18+08:00 | Task 008: protocol and market-parameter options, before any run |
| `d41dfc2ca3a03d6f0b69eae1a26b7a0cfb084cf0` | `a1b2cec0ff81640fa694788cec13e10c4fc9f7bf` | 2026-12-30T08:45:54+08:00 | Task 008: no trailing blank in the cell list |
| `aca6bb251632d4394b3c65beee2cf9a522389d85` | `b454bf4594f464aecb5a05dc747d8a8d7f81f60d` | 2026-12-30T08:49:26+08:00 | Task 008: freeze selection before evaluation |
| `f5ab39e5091d14cc528d70dbded8a1d7dfc60c7e` | `f09cb6c213f52e24c734e11a2b525ff212001914` | 2026-12-30T08:50:56+08:00 | Task 008: results and report |
| `2597cc4a4ab247ed621d1dd565b68d946bab0fa3` | `a856f8aa08e1ad9c169d2b9ee5029c15eef19079` | 2026-12-30T08:51:04+08:00 | Task 008: correct a cell count |
| `5418ea2a4ce029f15be6a4b01a91f3d3f6ab801d` | `71612f53b49717f08e11246be710d19af98e6853` | 2026-12-30T08:56:00+08:00 | Task 009: sliced TWAP benchmarks and protocol, before any run |
| `009ad6b74f55c8ab6201ee9596090d4fbe0ec900` | `c071274a199f24519bef58c05ad03bc1eee73a98` | 2026-12-30T08:58:57+08:00 | Task 009: free-size rules and best-route TWAP, added before evaluation |
| `8d1ba921eac53981b51f8149a871702b0ec6e578` | `a84a2833e5e654b5099449339af42fe4709883a4` | 2026-12-30T09:04:33+08:00 | Task 009: freeze selection before evaluation |
| `223b9e8c583b339ae5bc751a40a03c0bb8ccc2ce` | `57251e56b1995f975b93bfabad87b54699dc4929` | 2026-12-30T09:11:16+08:00 | Task 009: results, report and manuscript tables |
| `f8ee5b9c6eb2cdc82b3337f42c70baf82d3680b6` | `ff0114c27014a89ca27daae5572eec6263d1fd76` | 2026-12-30T09:14:29+08:00 | Task 010: split and size action sets, and training wrapper |
| `a328ea31284d81b13802d1b6c4a0f13d9209b1dd` | `17bd62696b7573d3d2f4bf0604ba3fd7cd2ea46c` | 2026-12-30T09:18:20+08:00 | Task 010: proposed training protocol with measured compute |
| `f46e3f08e8a92012ec30724e72962c2fc09ca3cf` | `d86aefb19e51e42be30bd08fce14018cefb31588` | 2026-12-30T09:28:15+08:00 | Task 010: approved; train on deepfrk (faster, same architecture as existing networks) |
| `94761bb22ce3698ed46356c2f2aafffc98c184cc` | `84f22642ca684d9f62ad6ecce3e1f4701fc4c4bd` | 2026-12-30T09:30:19+08:00 | Task 010: checkpoint scoring, rule tuning, evaluation, analysis and checks, written before any result |
| `ab728dfd0772a1d781ce91a3bb7e96df06e336d7` | `74ef27fe55f56f776994d00826e44da767d35387` | 2026-12-30T10:03:56+08:00 | Task 010: selected checkpoints and rule coefficients, before evaluation |
| `8fc8338113f319a4a0df431fbfb6409feea02e4f` | `6fbd266ab724a58a9b0617a27cea0ac456faf490` | 2026-12-30T10:11:14+08:00 | Task 010: results, checks and report |
| `7fc62a6fad17784eaf8b7a5b6433732554d941d6` | `803286779a2889b9f39b4daa3771ab008c0e46cc` | 2026-12-30T10:25:38+08:00 | Task 010: manuscript table rows |
| `60e4a61bf01cfbfa43e2a32547463b2323c5a112` | `e3018cb30280d56508c55510071f47ced1ec0ff8` | 2026-12-30T11:01:35+08:00 | task010: paired intervals for network comparisons and reorganized table rows |
| `9f4d15197a8bd7ae95458aa1275c4504421676f9` | `3a0b3ec2767b82a9a4354103a6b6d69638b65f0e` | 2026-12-30T11:29:53+08:00 | Draw every manuscript figure from one script and one style |
| `105bdec2f235991fcff76cef32530b07b35dc16f` | `b116ea68ff70ec18f439b93c279f73faa0c45cd7` | 2026-12-30T11:42:30+08:00 | Prepare the repository for release |
| `699c85ba3144d9797a8503dcc82b80688fc2e06f` | `b6485bbe8ee24a7536080e9ede25d0c9910c42e1` | 2026-12-30T12:07:42+08:00 | Fetch networks and data from Hugging Face; add scripts for paid sources |
| `c25bc12745056b084a11fd33a6ff307583471fd4` | `db539efecd51449738a43a183298247a3641e5c3` | 2026-12-30T13:48:22+08:00 | Pin the Hugging Face revision of the networks and data |
| `609650a845296eea2ac8a3da693e287b1f32a7a0` | `b931e7773b666aa9ed5f776558fae64119cb7713` | 2026-12-30T13:57:38+08:00 | Remove the daily variances derived from paid quotes |
