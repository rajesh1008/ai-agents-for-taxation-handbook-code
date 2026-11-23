# Chapter 6: The books beneath every return

Lakeview Bakery's synthetic 2025 books, loaded into `levy.ledger`, turned into
statements, mapped to Form 1120-S lines with an approval trail, and reconciled
to Schedule K line 18 through Schedule M-1.

| File | What it does |
|---|---|
| `coa.csv` | Lakeview's 39-account chart of accounts |
| `make_journal.py` | Deterministic generator for `lakeview_2025_journal.csv` (98 entries) |
| `mapping.csv` | Account -> tax line, with proposer, approver and notes |
| `lakeview.py` | The lab: TB, P&L, balance sheet, cash flow, gaps, tax lines, M-1 |
| `propose_mapping.py` | A model proposes mappings; scored against the reviewer (`--backend replay` works offline) |
| `mgmt.py` | Ratios, CVP break-even, NPV/IRR (bisection), activity-based costing |
| `fixtures/` | Sample QBO JournalEntry, Xero Journal and TallyPrime voucher payloads |

Run from `code/`:

```bash
python -m chapters.ch06_books.lakeview
python -m chapters.ch06_books.mgmt
pytest tests/test_ledger.py -q
```

All data is synthetic. Not tax advice.
