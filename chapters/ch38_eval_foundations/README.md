# Chapter 38: evaluation from first principles

The client answer desk: fifty questions over Ashgrove-51, answered by a
tool-calling agent (grok-4.20-0309-non-reasoning, temperature 0.7),
traced span by span, checked by code and read by hand.

| File | What it does |
| --- | --- |
| `desk.py` | four tools over the TY2025 engine, the fifty questions with engine gold, prompts v1 and v2 |
| `checks.py` | code-based checks; `phantom_handoff` and `year_substitution` were written from the error analysis |
| `desk_exp.py` | Experiments 1-3: arms v1_s0, v1_s1, v2_s0 (cached; replay is free) |
| `labels.py` | hand labels for all 150 traces, eight failure codes |
| `analysis.py` | Pareto, per-arm counts, check-versus-hand agreement |
| `lab38.py` | Lab 38: mutation tests on the checks |
| `exp1_first_checks.json` | the first run of the original checks, kept as recorded |
| `sources/` | OpenTelemetry GenAI extract, arXiv ids |

Shared code: `levy/evals/trace.py` (spans with OpenTelemetry GenAI
attribute names) and `levy/llm/xai_tools.py` (cached tool loop).

    python3 -m chapters.ch38_eval_foundations.desk_exp
    python3 -m chapters.ch38_eval_foundations.analysis
    python3 -m chapters.ch38_eval_foundations.lab38
    python3 -m pytest -q tests/test_eval_foundations.py
