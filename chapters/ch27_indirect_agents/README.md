# Chapter 27: indirect-tax agents

Run everything from `code/`. Model results are cached in `code/evals/cache`,
so the experiments reproduce without new API calls.

| File | What it does |
|---|---|
| `gold_taxability.py` | 36 development and 20 held-out items from Indiana SIB 29 (Sept 2025) App. A |
| `oracle_facts.py` | Hand-entered `FoodFacts` for all 56; the engine reproduces every verdict |
| `taxability_exp.py` | Closed, grounded, facts v1, facts v2 on both sets -> `taxability_results.json` |
| `cert_fixtures.py`, `cert_exp.py` | 12 SST F0003 certificates; judge vs extract-then-validate -> `cert_results.json` |
| `einvoice_fixtures.py`, `einvoice_exp.py` | 12 EN 16931 invoices; model vs `levy.indirect.einvoice` -> `einvoice_results.json` |
| `northbridge_feb.py` | Northbridge India, February 2027 GST month: work list and cash |
| `followup_exp.py` | Supplier letters, prompts v1 and v2, checked by `levy.indirect.followup` -> `followup_results.json` |
| `lakeview_feb.py` | Lakeview Bakery taxability master and February 2027 ST-103 |
| `sources/` | Bulletin 29 text, the EN 16931 1.3.17 Schematron, the 2026 USt 1 A form models, a s.18a UStG note |

Library code is in `levy/indirect/`: `taxability`, `certificates`, `einvoice`,
`itc_agent`, `followup`, `st103`, `de_vat_return`. Tests: `tests/test_indirect_agents.py`.

All businesses, people, VAT numbers and GSTINs are synthetic.
