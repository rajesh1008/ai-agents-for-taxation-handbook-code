# Chapter 57: Model strategy: gateways, routing and small models

Library code is in `levy/gateway/` (`catalogue.py`, `policy.py`,
`revalidate.py`); tests are in `tests/test_gateway.py`.

- `gateway_exp.py`: Experiment 1, 20,000 synthetic requests (seed 57)
  with seeded faults, through `decide()`. No model calls. Results:
  `gateway_results.json`.
- `local_exp.py`: Experiment 2, the 72 documents of Chapter 56 read by
  llama3.2 1B, qwen2.5 3B and qwen2.5 7B on the box's CPU through
  Ollama, compared with grok-4.20. Results: `local_results.json`.
- `change_exp.py`: Experiment 3, re-validating grok-4.7 (high, low, US
  endpoint) and grok-4.3 (none, low) against the incumbent on the
  extraction and letter gold sets. Cached xAI calls. Results:
  `change_results.json`.
- `distil_exp.py`: Experiment 4, distilling Chapter 24's model labels
  into a small classifier, against students trained on gold history.
  Cache-only. Results: `distil_results.json`.
- `lab57.py`: the redirect drill, re-validation of grok-4.3 'none' for
  letters (24 cached calls) and an alias probe. Results:
  `lab57_results.json`.

Run from `code/`, for example
`python3 -m chapters.ch57_model_strategy.lab57`. Cached runs replay
without a key; new xAI calls need `XAI_API_KEY` in the environment.
