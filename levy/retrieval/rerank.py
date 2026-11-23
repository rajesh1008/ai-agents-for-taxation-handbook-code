"""Cross-encoder reranking (BAAI/bge-reranker-base, MIT licence) on CPU.
A cross-encoder reads the question and the passage together, which is
slower than comparing two embeddings and usually better at telling the
provision that answers from the one that merely shares its words."""
from __future__ import annotations

MODEL = "BAAI/bge-reranker-base"


class Reranker:
    def __init__(self, model: str = MODEL):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        import torch
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            model, use_safetensors=True).eval()   # Ch48: no pickle

    def rerank(self, query, hits, chunks, top: int = 20, batch: int = 16):
        cand = hits[:top]
        scores = []
        with self.torch.no_grad():
            for i in range(0, len(cand), batch):
                pairs = [[query, chunks[j].text[:2000]] for j, _ in cand[i:i + batch]]
                enc = self.tok(pairs, padding=True, truncation=True, max_length=512,
                               return_tensors="pt")
                scores += self.model(**enc).logits.view(-1).tolist()
        order = sorted(zip(cand, scores), key=lambda x: -x[1])
        return [(j, s) for (j, _), s in order] + hits[top:]
