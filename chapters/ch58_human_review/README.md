# Chapter 58: Human review that means something

Library code is in `levy/review/hitl.py` and `levy/review/canary.py`;
tests are in `tests/test_hitl.py`.

- `review_exp.py`: Experiment 1, four review designs with grok-4.20 as
  reviewer: Part 1 on Chapter 56's 72 documents with 24 seeded errors,
  Part 2 on 48 natural errors from qwen2.5 3B and grok-4.20 on 120
  fresh messy documents. Cached. Results: `review_results.json`.
- `space_rule.py`: the thousands-space rule, run on grok-4.20's cached
  answers. Cache-only. Results: `space_rule_results.json`.
- `queue_exp.py`: Experiment 2, the season's first-review queue on
  Ashgrove's planning figures. No model calls. Results:
  `queue_results.json`.
- `canary_exp.py`: Experiment 3, seeding arithmetic and detection
  power. No model calls. Results: `canary_results.json`.
- `lab58.py`: review signals and authority rules on a synthetic month.
  Results: `lab58_results.json`.

Run from `code/`, for example
`python3 -m chapters.ch58_human_review.lab58`.
