"""BM25 with tokens that keep legal citations and amounts whole.

"164(b)(6)", "$40,400" and "1.6662-4" survive tokenisation as single
tokens, so a query that names a provision or an amount matches it
exactly. Everything else is lower-cased words with a short stop list.
"""
from __future__ import annotations

import math
import re
from collections import Counter

STOP = set("""a an and are as at be by for from has have in is it its of on or
shall such that the this to under was were which with any each""".split())
_TOK = re.compile(r"\d+\.\d+-\d+|\d+[A-Z]?(?:\([0-9A-Za-z]+\))+"
                  r"|\d+[A-Z]{1,2}\b|\$?\d[\d,]*(?:\.\d+)?%?|[a-z][a-z\-']+", re.I)


def tokens(text: str) -> list:
    out = []
    for t in _TOK.findall(text):
        t = t.lower().rstrip(",.")
        if t in STOP or len(t) < 2 and not t.isdigit():
            continue
        out.append(t)
        m = re.match(r"(\d+[a-z]?)\(", t)
        if m:                       # "164(b)(6)" also indexes "164"
            out.append(m.group(1))
    return out


class BM25:
    def __init__(self, docs, k1: float = 1.2, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(tokens(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = sum(self.len) / max(1, len(self.len))
        df = Counter()
        for c in self.tf:
            df.update(c.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.post = {}
        for i, c in enumerate(self.tf):
            for t in c:
                self.post.setdefault(t, []).append(i)

    def search(self, query: str, k: int = 50):
        scores = Counter()
        for t in set(tokens(query)):
            idf = self.idf.get(t)
            if idf is None:
                continue
            for i in self.post[t]:
                f = self.tf[i][t]
                denom = f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg)
                scores[i] += idf * f * (self.k1 + 1) / denom
        return scores.most_common(k)
