"""Reading a client's answer without inventing one.

A model may propose which fact an answer settles and what the value is. Code
accepts the proposal only if the client's own words contain the quote it
relies on, the value parses for the fact's type, and the answer carries no
hedge. Everything else goes back as a follow-up or to a person.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Optional

HEDGES = re.compile(r"\b(i think|i don.t think|i do not think|i believe|probably|maybe|not sure|i guess|roughly|about|around|"
                    r"same as last year|should be|might|i'll check|i will check|can't remember|"
                    r"don't remember|no idea)\b", re.I)


@dataclass(frozen=True)
class Proposal:
    fact: str
    status: str                 # "answered", "unclear", "declined", "not_addressed"
    value: Optional[str]
    quote: str                  # the client's words the value comes from


@dataclass(frozen=True)
class Decision:
    fact: str
    accepted: bool
    value: object
    reason: str


NUMBER_WORDS = {"no": 0, "none": 0, "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}


def _has_number(quote: str) -> bool:
    return bool(re.search(r"\d", quote)) or any(re.search(rf"\b{w}\b", quote, re.I) for w in NUMBER_WORDS)


def _parse(value: str, kind: str):
    v = (value or "").strip().lower()
    if kind == "bool":
        if v in ("yes", "true", "y"):
            return True
        if v in ("no", "false", "n"):
            return False
        raise ValueError("not yes or no")
    if kind == "int":
        return int(re.sub(r"[,\s]", "", v))
    if kind == "dollar":
        try:
            return Decimal(re.sub(r"[$,\s]", "", v))
        except InvalidOperation:
            raise ValueError("not an amount")
    return value.strip()


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower().replace("\u2019", "'")).strip()


def accept(p: Proposal, client_text: str, kind: str) -> Decision:
    no = lambda why: Decision(p.fact, False, None, why)
    if p.status != "answered":
        return no(p.status)
    q = _norm(p.quote)
    if not q or q not in _norm(client_text):
        return no("quote not in the client's words")
    if HEDGES.search(p.quote):
        return no("hedged: ask a follow-up")
    try:
        value = _parse(p.value, kind)
    except (ValueError, TypeError):
        return no(f"value does not parse as {kind}")
    if kind in ("int", "dollar") and not _has_number(p.quote):
        return no("number not in the quote")
    return Decision(p.fact, True, value, "accepted")
