# Chapter 16: retrieval over the tax code

Library code lives in `levy/retrieval/` (USLM parser, structural and window
chunking, BM25 with legal tokens, dense index with on-disk cache, rank fusion,
cross-encoder reranking, citation graph and companions, version store,
citable/explanatory split, evaluation).

| Script | Output |
|---|---|
| `run_retrieval.py` | `retrieval_results.json`, `experiment_output.txt`: recall at k and MRR, 8 conditions, 48 gold questions |
| `analyse.py` | `analysis_results.json`: equal word budgets, complete@5 with companions, misses |
| `as_of.py` | `as_of_output.txt`: version resolution examples |
| `cite_check.py` | `cite_check_results.json`: citation precision of a local model, closed-book vs grounded |

`cite_check.py` calls a local Ollama server at `http://localhost:11434` with
`qwen3-1.7b` and caches every response in `cite_check_cache.json`
keyed by a hash of model, system prompt and prompt, so re-runs are free.
Tests: `pytest tests/test_retrieval.py`.
