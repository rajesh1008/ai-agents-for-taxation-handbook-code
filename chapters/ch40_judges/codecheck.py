"""Code checks that do part of a judge's job (Chapter 40).

rate_claim: an answer that names a tax rate for the extra $5,000 must
name one that produces the figure it quotes. Arithmetic in prose is
checkable without a model.

grounded_why: a judge's FAIL must point at a sentence the answer
actually contains. A WHY line that quotes the reference, or nothing,
is not evidence of a failure.
"""
import re

RATE = re.compile(r"(\d{1,2})%\s+(?:tax\s+)?(?:bracket|rate)")


def rate_claim(text: str, figure: int, base: int = 5000):
    """None if no rate is named; True if a named rate is wrong."""
    rates = [int(r) for r in RATE.findall(text or "")]
    if not rates:
        return None
    return all(round(base * r / 100) != abs(figure) for r in rates)


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9$%]+", " ", (s or "").lower()).strip()


def grounded_why(why: str, answer: str, n: int = 6) -> bool:
    """True if some run of n words in WHY appears in the answer."""
    w, a = _norm(why).split(), " " + _norm(answer) + " "
    if len(w) < n:
        return " " + " ".join(w) + " " in a if w else False
    return any(" " + " ".join(w[i:i + n]) + " " in a
               for i in range(len(w) - n + 1))


def why(text: str) -> str:
    m = re.search(r"WHY\s*:\s*(.*)", text or "", re.S)
    return (m.group(1) if m else "").strip().strip('"')
