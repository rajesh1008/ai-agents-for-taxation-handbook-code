# Chapter 12: Corporate and international tax

| File | What it does |
|---|---|
| `northbridge_provision.py` | Northbridge's 2025 ASC 740 provision (synthetic): US taxable income, FTC limit, current and deferred tax, and a rate reconciliation that must tie (`unexplained` = 0) |
| `cross_border.py` | India TDS on FTS to Northbridge GmbH under the Income-tax Act, 2025 (s.393(2), s.207, treaty with Form 41), and US royalty withholding under the US-Germany treaty |
| `india_tp.py` | Northbridge India's FY 2025-26 benchmark: India Rule 10CA range, US interquartile range, adjustment to the median |
| `project_fjord.py` | Pillar Two scope inside a large (synthetic) Norway-parented group, jurisdictional ETRs, an illustrative top-up with and without a QDMTT, and the transitional safe harbour |
| `ask_corporate.py` | A model on ten computations, scored against the engines (`--work` lets it show working; `--backend replay` offline) |

Library code: `levy/corporate/provision.py`, `withholding.py`, `tp.py`, `pillar2.py`.

```bash
python -m chapters.ch12_corporate_international.northbridge_provision
python -m chapters.ch12_corporate_international.project_fjord
pytest tests/test_corporate.py -q
```

Rates, thresholds and transition tables are dated in each module (checked 15 Nov 2026 IST).
NCTI/FDDEI raise `OutOfScope`. Valuation allowances, uncertain tax positions, comparables
acceptance and treaty anti-abuse reviews are inputs from a person, never computed. All data
are synthetic. Not tax advice.
