"""Embedding search with a small local model (BAAI/bge-small-en-v1.5,
33M parameters, MIT licence) on CPU. Embeddings are cached on disk by a
hash of the chunk texts, so rebuilding the index after a corpus change
re-embeds only when the texts changed."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
CACHE = Path(__file__).resolve().parents[2] / "evals" / "embeddings"


class Embedder:
    def __init__(self, model: str = MODEL):
        from transformers import AutoModel, AutoTokenizer
        import torch
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model)
        self.model = AutoModel.from_pretrained(
            model, use_safetensors=True).eval()   # Ch48: no pickle
        self.name = model

    def encode(self, texts, batch: int = 64, max_len: int = 256):
        out = []
        with self.torch.no_grad():
            for i in range(0, len(texts), batch):
                enc = self.tok(texts[i:i + batch], padding=True, truncation=True,
                               max_length=max_len, return_tensors="pt")
                h = self.model(**enc).last_hidden_state[:, 0]     # CLS
                h = self.torch.nn.functional.normalize(h, dim=-1)
                out.append(h.numpy())
        return np.vstack(out) if out else np.zeros((0, 384), "float32")


class DenseIndex:
    def __init__(self, texts, embedder: Embedder, tag: str = ""):
        self.emb = embedder
        key = hashlib.sha256(("\n\x00".join(texts) + embedder.name).encode()).hexdigest()[:16]
        CACHE.mkdir(parents=True, exist_ok=True)
        f = CACHE / f"{tag}{key}.npy"
        if f.exists():
            self.vecs = np.load(f)
        else:
            self.vecs = embedder.encode(texts).astype("float32")
            np.save(f, self.vecs)

    def search(self, query: str, k: int = 50):
        q = self.emb.encode([QUERY_PREFIX + query])[0]
        s = self.vecs @ q
        idx = np.argsort(-s)[:k]
        return [(int(i), float(s[i])) for i in idx]
