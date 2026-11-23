# Chapter 24: bookkeeping and reconciliation agents

Synthetic data for Lakeview Bakery LLC (2025 history, 2026 bank feed, December 2026 statement).

| Script | What it does | Model |
|---|---|---|
| `make_lakeview_2026.py` | Writes `history_2025.csv`, `bank_2026.csv`, `dec_bank.csv`, `dec_book.csv`, `dec_gold.json` | none |
| `categorise_exp.py` | Rules, amount guard, similarity, model only and the cascade on 579 lines → `categorise_results.json` | xAI, cached |
| `rec_exp.py` | Nine reconciliation exceptions: rules, neutral and pressure briefs, raw and structured → `rec_results.json` | xAI, cached |
| `cleanup_memo.py` | Casa Reyes diagnosis memo, free and grounded, figures checked → `cleanup_memo_results.json` | xAI, cached |
| `close_dec.py` | December close: proposals, the write boundary, evidence pack, bank-rules export → `close_dec_output.txt`, `evidence_pack_2026-12.md`, `bank_rules_export.csv` | none |

Library: `levy.bookkeeping` (`categorise`, `exceptions`, `proposals`, `evidence`). Tests: `tests/test_bookkeeping.py`.

Run from `code/`, e.g. `python -m chapters.ch24_bookkeeping_agents.close_dec`.
