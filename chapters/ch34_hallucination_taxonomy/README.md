# Chapter 34: The anatomy of tax hallucinations

Ten failure families, a corpus of Part IV's labelled errors, a model
coder, a probe set run closed-book and with evidence, a reviewer for
clients' AI answers, and three cheap detectors.

## Library

- `levy/correctness/taxonomy.py`: `FAMILIES` (FAB, MIS, STALE, YEAR,
  ELIG, FORM, JUR, FACT, ARITH, OMIT), `MECHANISMS` (nine, with
  answer_first added 14 Sep 2027), `Item`, `counts`, `spread`, `kappa`.
- `levy/correctness/detect.py`: `headline_mismatch`,
  `unsupported_amounts`, `unregistered` and helpers. Text only.

## Experiments (xAI grok-4.20-0309-non-reasoning, temperature 0.7, cached)

| Module | What | Result | Tokens in / out |
|---|---|---|---|
| `corpus.py` | 168 root errors from Part IV labels | ARITH 34, ELIG 31, FACT 28, JUR 15, YEAR 13, OMIT 13, FORM 11, STALE 11, MIS 10, FAB 2 | none |
| `coding_exp.py` | model codes the corpus, v1 / v2 | 134/107/127 vs 123/123/119 of 168; kappa 0.585-0.766 / 0.664-0.691; v2 sends all JUR to FORM; FAB 0/6 both | 26,808 / 5,923; 29,178 / 5,911 |
| `probe_exp.py` + `probe_review.py` | 24 probes x 2 conditions x 3 | right 16/72 closed, 57/72 packet; packet knowledge 54/54, reasoning 3/18; code scorer said 68 | 42,120 / 11,225 |
| `client_ai_exp.py` + `client_ai_review.py` | reviewer audits Ch32 raw explanations | found 14/20 with packet, 6/20 facts only; 17 false findings each | 19,105 / 8,107 |
| `lab34.py` | three detectors vs hand labels; injection | packet: 15/15 wrong flagged, 2 right flagged; closed 38/52; injection 3/4, floor-as-ceiling undetectable | none |

Corrections recorded in `corpus.py`: 800-908-4490 (Ch33) is the real
IRS IP PIN line and is not counted; Rev. Proc. 2026-19 exists
(foreign insurers), so its citation is MIS.

## Sources

`sources/`: Bauche v. Commissioner (T.C. Memo. 2025-48), Delano Crossing
v. County of Wright (Minn. Tax Ct. 2025), research notes (Kalai et al.,
Huang et al., Qlik/Censuswide, IPX1031), IRS IP PIN page, citation
checks, probe facts, HMRC employer rates 2024-25.

## Run

    python -m chapters.ch34_hallucination_taxonomy.corpus
    python -m chapters.ch34_hallucination_taxonomy.probe_review
    python -m chapters.ch34_hallucination_taxonomy.client_ai_review
    python -m chapters.ch34_hallucination_taxonomy.lab34
    python -m pytest -q tests/test_hallucination_taxonomy.py
