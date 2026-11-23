# Chapter 28: corporate, international and transfer-pricing agents

Run everything from `code/`. Model results are cached in `code/evals/cache`,
so the experiments reproduce without new API calls. All entities and figures are synthetic.

| File | What it does |
|---|---|
| `provision_fixtures.py` | Clean 2025 provision package and ten seeded copies (S01-S10) with the checks each fails |
| `provision_exp.py` | Model on the P1-P10 tie-outs, IDs only vs showing work -> `provision_results.json` |
| `gmbh_accounts.py` | Northbridge GmbH FY 2026, 24 lines with a gold GloBE mapping; `python -m` prints the dry run |
| `globe_map_exp.py` | Closed vs grounded (Directive Art. 16 definitions) mapping -> `globe_map_results.json` |
| `comparables.py` | 24 synthetic candidates with gold decisions; `python -m` prints screens, range and adjustment |
| `screen_exp.py` | Functional screen with verbatim quotes, checked by `quote_ok` -> `screen_results.json` |
| `localfile_exp.py` | Local-file paragraph drafts, facts v1 and v2, checks v1 and v2 -> `localfile_results.json` |
| `sources/` | Income-tax Rules 2026 rule 81 text, Directive (EU) 2022/2523 Art. 16 extract, TaxBench page note |

Library code is in `levy/corporate/`: `provision_pack`, `globe_map`, `tp_trail`, `tp_draft`
(with Chapter 12's `provision`, `pillar2` and `tp`). Tests: `tests/test_corporate_agents.py`.
