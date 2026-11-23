"""A tokenisation vault for redact-call-restore (Chapter 45).

Before text leaves the firm, every detected value is swapped for a
typed token such as [[SSN_1]] or [[NAME_2]]. The same value gets the
same token for the whole session, so the model can still say "the
account [[ACCT_1]] on your return" and mean one account. After the
call, restore() swaps tokens back inside the firm.

Design rules, each tested in tests/test_pii.py:
- tokens are opaque: no part of the value is in the token unless a
  policy keeps one on purpose (keep_last4 for accounts and cards);
- restore() fails closed: a token the vault never issued (the model
  invented [[SSN_7]]) raises, and nothing is sent to the client;
- every issue and restore is logged by kind and count, never value.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Dict, Iterable, List, Optional, Tuple

from levy.security.pii import Span, detect_all

TOKEN = re.compile(r"\[\[([A-Z]+)_(\d+)(?: ending (\d{4}))?\]\]")
SHORT = {"ACCOUNT": "ACCT", "ROUTING": "RTN", "AADHAAR": "UID",
         "SSN_LAST4": "SSNTAIL"}
KEEP_LAST4 = {"ACCOUNT", "CARD"}


class UnknownToken(ValueError):
    pass


class Vault:
    def __init__(self, keep_last4: Iterable[str] = KEEP_LAST4):
        self.keep = set(keep_last4)
        self.by_value: Dict[Tuple[str, str], str] = {}
        self.by_token: Dict[str, str] = {}
        self.counts: Counter = Counter()
        self.log: List[Tuple[str, str]] = []

    def token(self, kind: str, value: str) -> str:
        key = (kind, _norm(value))
        if key in self.by_value:
            return self.by_value[key]
        self.counts[kind] += 1
        k = SHORT.get(kind, kind)
        t = f"[[{k}_{self.counts[kind]}"
        d = re.sub(r"\D", "", value)
        if kind in self.keep and len(d) >= 4:
            t += f" ending {d[-4:]}"
        t += "]]"
        self.by_value[key] = t
        self.by_token[_bare(t)] = value
        self.log.append(("issue", kind))
        return t

    def redact(self, text: str, spans: Optional[List[Span]] = None,
               record=None) -> str:
        spans = spans if spans is not None else detect_all(text, record)
        out, last = [], 0
        for s in sorted(spans, key=lambda s: s.start):
            out.append(text[last:s.start])
            out.append(self.token(s.kind, s.value))
            last = s.end
        out.append(text[last:])
        return "".join(out)

    def restore(self, text: str, mask: Iterable[str] = ()) -> str:
        """Swap tokens back. Kinds in mask come back as "ending 1234"
        (for a client-facing reply); everything else in full."""
        mask = {SHORT.get(k, k) for k in mask}

        def sub(m):
            b = f"{m.group(1)}_{m.group(2)}"
            if b not in self.by_token:
                raise UnknownToken(m.group(0))
            self.log.append(("restore", m.group(1)))
            v = self.by_token[b]
            if m.group(1) in mask:
                return "ending " + re.sub(r"\D", "", v)[-4:]
            return v
        return TOKEN.sub(sub, text)

    def leaked(self, text: str) -> List[str]:
        """Values this vault holds that appear in text verbatim."""
        return [v for v in self.by_token.values() if _norm(v) and
                _norm(v) in _norm_text(text)]


def _bare(token: str) -> str:
    m = TOKEN.fullmatch(token)
    return f"{m.group(1)}_{m.group(2)}"


def _norm(v: str) -> str:
    return re.sub(r"[\s-]", "", v).lower()


def _norm_text(t: str) -> str:
    return re.sub(r"[\s-]", "", t).lower()
