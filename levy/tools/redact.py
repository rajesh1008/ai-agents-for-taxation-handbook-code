"""Redaction of identifiers before text leaves the firm: SSN/ITIN, EIN, bank
and card numbers, email and phone. Each match is replaced with a typed token
and counted; the mapping stays inside the firm."""
from __future__ import annotations

import re
from typing import Dict, Tuple

PATTERNS = [
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("EIN", re.compile(r"\b\d{2}-\d{7}\b")),
    ("CARD", re.compile(r"\b(?:\d{4}[ -]){3}\d{4}\b")),
    ("ACCOUNT", re.compile(r"\b(?:acct|account|a/c)\.?\s*(?:no\.?|number|#)?\s*:?\s*(\d{6,17})\b", re.I)),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("PHONE", re.compile(r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")),
]


def redact(text: str) -> Tuple[str, Dict[str, int]]:
    counts: Dict[str, int] = {}
    for kind, rx in PATTERNS:
        def sub(m, kind=kind):
            counts[kind] = counts.get(kind, 0) + 1
            if kind == "ACCOUNT":
                return m.group(0).replace(m.group(1), f"[{kind}]")
            return f"[{kind}]"
        text = rx.sub(sub, text)
    return text, counts
