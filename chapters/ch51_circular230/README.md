# Chapter 51: Circular 230 and the practitioner's duties

Everything here is synthetic: clients, flows, invoices, review logs,
proxy logs and memos. The rules are real as saved and checked on the
dates in `sources/sources.txt`; nothing here is legal advice.

| File | What it does | Output |
|---|---|---|
| `duty_map.py` | Ashgrove's duty map, draft and final, checked for gaps | `duty_map_results.json` |
| `consent_exp.py` | Experiment 1: a season's flows against the consent ledger; section 6713 exposure | `consent_results.json` |
| `fees_exp.py` | Experiment 2: three billing policies through the fee lint | `fees_results.json` |
| `supervision_exp.py` | Experiment 3: pattern, rubber-stamp and shadow-AI reports | `supervision_results.json` |
| `quiz_exp.py` | Experiment 4: 16 rule questions, two models, closed and open book (64 cached calls) | `quiz_results.json` |
| `memos.py` | Eight memos (prose and structured record) with labelled defects | |
| `advice_exp.py` | Experiment 5: memo review by two models, two prompts (32 cached calls), and the structured check | `advice_results.json` |
| `lab51.py` | Lab 51: the fixed season, failure injection on the purpose match, hold without the viewer fix | `lab51_results.json` |

Library code: `levy/practice/duties.py`, `consent_audit.py`,
`penalties.py`, `fees.py`, `supervision.py`, `advice.py`. Run from
`code/`, e.g. `python3 -m chapters.ch51_circular230.consent_exp`. Model
calls replay from the cache. Tests: `tests/test_practice.py`.
