"""IRS publications as retrievable explanation (not authority).

Publications explain the law in plain language, which is exactly why
embedding search loves them, and they are not authority under Treas.
Reg. 1.6662-4(d)(3)(iii). They are chunked by heading and tagged
kind="publication" so the weighting step can tell them apart.
"""
from __future__ import annotations

import html
import re

from levy.retrieval.chunk import Chunk


def chunks_from_html(path: str, pub: str, max_words: int = 250):
    s = open(path, encoding="utf-8", errors="ignore").read()
    m = re.search(r'<div[^>]+class="[^"]*field--name-body[^"]*"', s)
    if m:
        s = s[m.start():]
    s = re.sub(r"(?is)<(script|style|nav|footer).*?</\1>", " ", s)
    parts = re.split(r"(?i)<h[2-4][^>]*>(.*?)</h[2-4]>", s)
    out, heading = [], pub
    for i, part in enumerate(parts):
        if i % 2 == 1:
            heading = re.sub(r"<[^>]+>", " ", part)
            heading = html.unescape(re.sub(r"\s+", " ", heading)).strip()
            continue
        text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", part))).strip()
        words = text.split()
        for j in range(0, len(words), max_words):
            body = " ".join(words[j:j + max_words])
            if len(body.split()) < 25:
                continue
            out.append(Chunk(f"irs/{pub}#{len(out)}", f"{pub.upper()} {heading}\n{body}",
                             (), pub, kind="publication"))
    return out
