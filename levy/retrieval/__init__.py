"""levy.retrieval: search over the authority corpus (Chapter 16).

uslm     parse the official USLM XML of a US Code title into provisions
chunk    structural chunks (and a fixed-window baseline for comparison)
bm25     lexical search with legal-citation-aware tokens
dense    embedding search (a small local model)
hybrid   reciprocal rank fusion, cross-reference expansion, filters
rerank   cross-encoder reranking
weigh    authority weighting: similarity is not authority
evaluate recall@k and friends against a gold set
"""
