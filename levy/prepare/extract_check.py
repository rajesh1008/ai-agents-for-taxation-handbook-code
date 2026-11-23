"""Check extracted facts against the page they came from.

The model reads documents; this module checks, without the truth, that
every amount it returned is printed on the page (after OCR letters are
mapped back to digits and spaced thousands closed up), that withholding
does not exceed wages, that qualified dividends do not exceed ordinary
dividends, and that the W-2 count matches. Any reason returned routes the
document set to a person (Chapter 15's verifier queue).
"""
from __future__ import annotations
import re
from decimal import Decimal

BACK = {"O": "0", "o": "0", "l": "1", "I": "1", "S": "5", "B": "8"}


def normalise(text):
    t = "".join(BACK.get(ch, ch) for ch in text)
    return re.sub(r"(?<=\d)[ ,](?=\d{3})", "", t)


def amounts(facts):
    for w in facts.get("w2s", []):
        yield w.get("wages"); yield w.get("federal_withholding")
    for i in facts.get("interest", []):
        yield i.get("interest")
    for d in facts.get("dividends", []):
        yield d.get("ordinary_dividends"); yield d.get("qualified_dividends")


def validate(facts, doc):
    """Return reasons to route to a person; never uses the truth."""
    why, norm = [], normalise(doc)
    for a in amounts(facts):
        try:
            s = f"{Decimal(str(a).replace(',', '')):.2f}"
        except Exception:
            why.append(f"unparseable amount {a!r}"); continue
        # boundary-aware: 4875.99 must not match inside 84875.99
        if not re.search(r"(?<![\d.])" + re.escape(s) + r"(?!\d)", norm):
            why.append(f"{s} not found in document")
    for w in facts.get("w2s", []):
        try:
            if Decimal(str(w["federal_withholding"])) > \
                    Decimal(str(w["wages"])):
                why.append("withholding exceeds wages")
        except Exception:   # Chapter 66: an unreadable value is a finding
            why.append("W-2 withholding or wages unreadable")
    for d in facts.get("dividends", []):
        try:
            if Decimal(str(d["qualified_dividends"])) > \
                    Decimal(str(d["ordinary_dividends"])):
                why.append("qualified exceeds ordinary")
        except Exception:   # Chapter 66: an unreadable value is a finding
            why.append("dividend amounts unreadable")
    n_w2 = len(re.findall(r"Form W-2", doc))
    if n_w2 != len(facts.get("w2s", [])):
        why.append(f"{len(facts.get('w2s', []))} W-2s extracted, "
                   f"{n_w2} in document")
    return why
