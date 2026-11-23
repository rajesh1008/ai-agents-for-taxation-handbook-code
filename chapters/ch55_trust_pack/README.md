# Chapter 55: The trust pack

- `clients.py`: 4,950 synthetic clients (totals from Chapters 51-54).
- `letter_exp.py`: Experiment 1, letter clauses and separate 7216
  consents. Results: `letter_results.json`.
- `vendors.py`, `vendor_exp.py`: Experiment 2, eight vendors reviewed.
  Results: `vendor_results.json`.
- `pack_exp.py`: Experiment 3, the Carters' evidence pack in
  `pack/carters_2027/` and five failures. Results: `pack_results.json`.
- `dpa_llm_exp.py`: Experiment 4, contract extracts in `dpas/`, 6
  cached calls. Results: `dpa_llm_results.json`.
- `lab55.py`: derived vendor data classes and three packs.
  Results: `lab55_results.json`.
- `sources/sources.txt`.

Library: `levy/trust/{letter,vendor,pack}.py`. Tests: `tests/test_trust.py`.
