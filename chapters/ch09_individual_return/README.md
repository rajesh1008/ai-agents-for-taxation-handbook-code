# Chapter 9: The individual return

| File | What it does |
|---|---|
| `carters.py` | The Carters' 2025 facts (synthetic) and the corrected return: Form 8949 with RSU basis repaired and 1099-DA basis from records, Schedule E with Form 8582, and every 1040 line with its trace. Owes $1,388, as in Chapter 1 |
| `ask_carters.py` | A model prepares the same return twice, from the documents alone and from every fact; scored against the engine (`--backend replay` offline) |

Library code: `levy/individual/facts.py` (household facts), `basis.py` (8949 basis repair and
box letters, `BasisGap` when evidence is missing), `return1040.py` (MACRS, Schedule E and 8582,
Schedule A and the SALT cap, 2441, 8812, 5695, 8959, 8960, payments), `eitc.py` (2025 EITC as
an eligibility tree, then the amount), `interview.py` (fact gaps and the questions to ask).

```bash
python -m chapters.ch09_individual_return.carters
python -m chapters.ch09_individual_return.ask_carters --backend replay
pytest tests/test_individual.py -q
```

Scope: married filing jointly or single, wages, interest, dividends, capital gains, one or more
rentals, the credits above. Anything else raises `OutOfScope`. Parameters are dated in each
module (checked 15 Nov 2026 IST). All data is synthetic. Not tax advice.
