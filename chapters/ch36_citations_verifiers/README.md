# Chapter 36: Citations, grounding and verifiers

Every sentence carries a citation and a quote; every citation is
resolved against held text, every quote is found in it, and a judge
decides whether the text supports the sentence. The gate fails closed
and abstains when nothing passes.

## Library (`levy/verify/`)

- `outline.py`: `statute(text, rank=CODE|CFR)`, `revproc`; example
  level; `DuplicatePinpoint`.
- `registry.py`: `HELD` (IRC 1362, reg 301.7701-3, Circular 230
  10.37, Rev. Proc. 2013-30 and 2026-35) with coverage, `DOCS` with
  editions, `KNOWN` notes, `paragraphs()`.
- `resolver.py`: `resolve` -> RESOLVED, NO_SUCH_PINPOINT,
  WRONG_EDITION, WRONG_REPORTER, NOT_HELD, UNPARSED.
- `entail.py`: lexical, v1 (yes/no), v2 (verdict + quote) judges.
- `loop.py`: `check`, `feedback`, `run` (two revisions, abstain).
- `consistency.py`: pass@k, pass^k, majority, calibration, ECE,
  selective answering.
- `cases.py`: `lookup` -> RESOLVED, CITATION_ELSEWHERE,
  NAME_NEAR_MISS, NOT_HELD (Harber and Buckeye Trust citations).
- `india.py`: which-Act check (1961 / 2025) with a sourced concordance.

## Experiments (xAI grok-4.20-0309-non-reasoning, cached)

| Module | What | Result | Tokens in / out |
|---|---|---|---|
| `resolve_exp.py` | Ch29's 32 citations | 17 stopped, all 3 fabrications; Ch14 parser misread 6 | none |
| `entail_exp.py` | 57 pairs x 3 judges x 3 samples | false accepts lexical 16/40, v1 5/120, v2 0/120 | v1 75,204 / 7,062; v2 86,148 / 7,096 |
| `loop_exp.py` | 14 questions x 3, closed / shown | closed 42/42 abstained; shown 35 right, 2 abstained, 5 wrong; 59 claims kept, 59 faithful by hand | gen 175,681 / 29,006; judge 34,410 / 4,061 |
| `consist_exp.py` | 5 samples at 0.7 with confidence | arith pass@1 .583, pass@5 .917, pass^5 .167; ECE closed 27.4, shown 6.7, all 13.2 | 203,130 / 28,119 |
| `lab36.py` | stages + 8 injections + ablation | 0 fabricated released; 7/7 faults caught; judge and quote check each catch faults the other misses | 8 judge calls |

`loop_results_v1.json` is the first run (15 bracketed citations
UNPARSED), kept as a record.

## Sources

`sources/cases_and_studies_extract.txt` (Harber from the National
Archives PDF; BAILII bot-checked the box; Buckeye Trust via Mint and
DPNC; Ayinde; Magesh et al.; India concordance, with the official CBDT
utility returning Access Denied). `sources/research_notes_2026-11-16.txt`
(arXiv abstracts; reporter checks; Find Case Law licence terms, which is
why no automated case search is run; Form 2553 instructions edition).

## Run

    python -m chapters.ch36_citations_verifiers.resolve_exp
    python -m chapters.ch36_citations_verifiers.entail_exp
    python -m chapters.ch36_citations_verifiers.loop_exp
    python -m chapters.ch36_citations_verifiers.consist_exp
    python -m chapters.ch36_citations_verifiers.lab36
