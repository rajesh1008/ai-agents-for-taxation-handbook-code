"""Asking good questions: one fact at a time, in the client's words.

`check` applies rules a reviewer could apply by hand. It is used on templates
and on any question a model writes before it reaches a client.
"""
from __future__ import annotations

import re
from typing import Dict, List

JARGON = ["agi", "magi", "basis", "schedule ", "form 1040", "1040 line", "qss", "qualifying surviving spouse",
          "head of household", "filing status", "fact graph", "section ", "§", "pub ", "publication ",
          "w-4", "k-1", "depreciation", "carryover", "carryforward", "passive", "estimated tax penalty",
          "taxable", "deduction", "itemize", "line "]
HEDGE_INVITES = ["if you are not sure", "if you don't know", "if you do not know", "not sure"]
MAX_WORDS = 30


def sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.?!])\s+", text.strip()) if s.strip()]


def syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups)
    if w.endswith("e") and n > 1 and not w.endswith(("le", "ee")):
        n -= 1
    return max(1, n)


def reading_ease(text: str) -> float:
    """Flesch reading ease: 206.835 - 1.015 (words/sentence) - 84.6 (syllables/word)."""
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
    if not words:
        return 100.0
    s = max(1, len(sentences(text)))
    syl = sum(syllables(w) for w in words)
    return round(206.835 - 1.015 * len(words) / s - 84.6 * syl / len(words), 1)


def asks(text: str) -> int:
    """How many separate things the text asks for: question marks, plus
    'please send/upload/tell' requests, plus asks joined by 'and' or 'or'
    inside one question."""
    n = text.count("?")
    n += len(re.findall(r"\b(?:please|kindly)\s+(?:send|upload|tell|confirm|provide|let us know)", text, re.I))
    for q in re.findall(r"[^.?!]*\?", text):
        if re.search(r"\b(?:and|or)\s+(?:did|do|does|is|are|was|were|have|has|how|what|when|which|who|whether)\b",
                     q, re.I):
            n += 1
    return n


def check(text: str, max_words: int = MAX_WORDS) -> Dict[str, object]:
    low = text.lower()
    words = len(re.findall(r"\S+", text))
    problems = []
    if asks(text) > 1:
        problems.append("more than one ask")
    jargon = [j.strip() for j in JARGON if j in low]
    if jargon:
        problems.append("jargon: " + ", ".join(jargon))
    if words > max_words:
        problems.append(f"{words} words")
    if re.search(r"\b\d{3}-\d{2}-\d{4}\b|\b\d{9}\b", text):
        problems.append("contains an identifier")
    return {"ok": not problems, "problems": problems, "words": words, "asks": asks(text),
            "reading_ease": reading_ease(text)}


def with_reason(question: str, why_plain: str) -> str:
    """The template: the question, then one short reason, then permission not to know."""
    return f"{question} {why_plain} If you are not sure, just say so and we will look into it."
