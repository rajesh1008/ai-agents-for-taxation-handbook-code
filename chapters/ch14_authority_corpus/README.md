# Chapter 14: The authority corpus

| File | What it does |
|---|---|
| `build_corpus.py` | Builds a small corpus of IRC 164(b) and 170 in every version that matters for 2025-2027, with provenance; reports dangling cross-references; checks stored text against the words each amendment inserted |
| `two_clocks.py` | The SALT cap by tax year and knowledge date (2025 before and after July 2025, 2026, 2027, 2030) |
| `carters_daf.py` | Emily Carter's donor-advised-fund question answered from the 2023 edition (v0) and from the versioned corpus |
| `ask_corpus.py` | A model on ten changed-law questions, closed-book and grounded, with citations checked against the corpus (`--backend replay` offline) |
| `statute_text.json` | Public-domain statute text: 164(b)(6) from the 2023 govinfo edition; 164(b)(6)-(7), 170(b)(1)(I) and 170(p) as rendered by Cornell LII; 170(p) from the 2023 edition. Retrieved 15 Nov 2026 IST |

Library code: `levy/corpus/sources.py`, `cite.py`, `provisions.py`, `versions.py`, `weight.py`, `corpus.py`.

```bash
python -m chapters.ch14_authority_corpus.build_corpus
python -m chapters.ch14_authority_corpus.carters_daf
pytest tests/test_corpus.py -q
```

The source registry's licence notes are an engineering summary, not legal advice; have counsel
review your own. Levy annotates source discrepancies and never edits source text. The Carters'
inputs are synthetic 2025 amounts reused as a 2026 estimate. Not tax advice.
