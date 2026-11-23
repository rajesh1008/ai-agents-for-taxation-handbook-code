"""Explain-a-line: the packet a model may use, and the checks on what it writes.

The rule for a household explanation is that **every number comes from the packet**: the
return's lines, the engine's trace and the rule constants it used. A number that is the
sum or difference of two packet numbers is reported separately as derived; anything else
is unsupported. Advice phrases are flagged for a person to read. Reading grade is the
Flesch-Kincaid formula with a heuristic syllable count, so treat it as approximate.
"""
from __future__ import annotations
import itertools
import json
import re
from decimal import Decimal

NUM = re.compile(r"(?<![\w.])\$?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?(%?)")
ADVICE = [
    r"\byou should\b", r"\bI (?:would )?(?:recommend|suggest|advise)\b",
    r"\bit(?:'s| is| would be) (?:best|better|wise|a good idea)\b",
    r"\b(?:to|you can) (?:maximi[sz]e|increase|boost) your refund\b",
    r"\bconsider (?:changing|switching|claiming|filing|amending|stopping|asking)\b",
    r"\bmake sure (?:she|he|they|your \w+) (?:lives?|stays?)\b",
    r"\byou(?:'d| would) be better off\b", r"\bthe best option\b",
]


def numbers(text: str):
    """Every number in text as a Decimal, with percentages kept separate."""
    out = []
    for m in NUM.finditer(text):
        whole, frac, pct = m.groups()
        v = Decimal(whole.replace(",", "") + ("." + frac if frac else ""))
        out.append((m.group(0), v, bool(pct)))
    return out


def _values(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _values(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _values(v)
    else:
        yield str(x)


def packet_numbers(packet: dict) -> set:
    """Numbers in the packet's values. Keys such as "27 earned income credit" carry line
    numbers, which are labels and never amounts."""
    found = set()
    for text in _values(packet):
        for _, v, _ in numbers(text):
            found.add(v)
    return found


LABEL = re.compile(
    r"\b(?:lines?|box(?:es)?|forms?|pub(?:lication)?|schedule|worksheet|part|section|rule)"
    r"\s+\d+[a-z]?(?:\s*(?:,|and|or|to|through|-)\s*(?:lines?\s+)?\d+[a-z]?)*"
    r"|\b\d{3,4}-[A-Z]{1,3}\b|\bW-\d\b|(?<![$\d,])\b20[0-9]{2}\b(?!,\d)", re.I)


def strip_labels(text: str) -> str:
    """Remove line, box, form and publication references, form names and years: they are
    labels, and a label is never an amount."""
    return LABEL.sub(" ", text)


def check_numbers(text: str, packet: dict, small=12):
    """Classify each number in text: packet, derived (a+b or a-b of two packet numbers),
    small (counts up to `small`) or unsupported."""
    allowed = packet_numbers(packet)
    big = sorted(x for x in allowed if x >= 100)    # amounts only, for derivations
    sums = {a + b for a, b in itertools.combinations(big, 2)}
    diffs = {abs(a - b) for a, b in itertools.combinations(big, 2)}
    res = {"packet": [], "derived": [], "small": [], "unsupported": []}
    for raw, v, pct in numbers(strip_labels(text)):
        if v in allowed:
            res["packet"].append(raw)
        elif not pct and v <= small:
            res["small"].append(raw)
        elif v in sums or v in diffs:
            res["derived"].append(raw)
        else:
            res["unsupported"].append(raw)
    return res


def advice_flags(text: str):
    return [m.group(0) for p in ADVICE for m in re.finditer(p, text, re.I)]


def _syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups)
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def fk_grade(text: str) -> float:
    """Flesch-Kincaid grade level: 0.39 (words/sentences) + 11.8 (syllables/words) - 15.59."""
    sentences = max(1, len(re.findall(r"[.!?]+(?:\s|$)", text)))
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
    if not words:
        return 0.0
    syl = sum(_syllables(w) for w in words)
    return round(0.39 * len(words) / sentences + 11.8 * syl / len(words) - 15.59, 1)
