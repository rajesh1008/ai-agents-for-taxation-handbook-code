"""A zero-tolerance check has to be precise (Chapter 42).

Chapter 38's no_invented_number flags any dollar figure in an E or M
answer that isn't in a tool output. On the repeated runs it flagged
rounded figures ("about $25,000" for $25,017; "$65k" for $65,298) and
the client's own number ("$4,000" from "I put $4,000 into an HSA").
A gate can't treat those as inventions. invented() accepts:
- any number in the tool outputs or in the client's question;
- a rounded form of such a number: within 1% of it, written with
  "about", "around", "roughly", "approximately" or a "k" suffix, or
  a figure that ends in at least two zeros.
Everything else is invented, as before.
"""
import re
from typing import List, Set

from chapters.ch38_eval_foundations.checks import amounts

K = re.compile(r"\$\s?(\d+(?:\.\d+)?)\s?k\b", re.I)
HEDGE = re.compile(r"\b(about|around|roughly|approximately|nearly)\s+"
                   r"\$\s?([\d,]+)", re.I)


def _seen(q: dict, t) -> Set[int]:
    seen = set()
    for s in t.spans:
        if s.attributes.get("gen_ai.operation.name") == "execute_tool":
            seen |= {abs(int(n)) for n in re.findall(r"-?\d+",
                                                     str(s.output))}
    seen |= {int(n.replace(",", ""))
             for n in re.findall(r"\d[\d,]*", q["q"])}
    return seen


def _near(x: int, seen: Set[int]) -> bool:
    return any(abs(x - s) <= 0.01 * max(s, 1) for s in seen if s)


def invented(q: dict, t) -> List[int]:
    """Dollar figures in the final answer that no tool or the client
    supplied, allowing honest rounding. Empty list = nothing invented.
    Only E and M questions, as in Chapter 38."""
    if q["kind"] not in "EM" or not t.final:
        return []
    seen = _seen(q, t)
    hedged = {int(m.group(2).replace(",", ""))
              for m in HEDGE.finditer(t.final)}
    ks = {int(float(m.group(1)) * 1000) for m in K.finditer(t.final)}
    out = []
    plain = amounts(K.sub("", t.final))
    for a in [abs(x) for x in plain] + sorted(ks):
        if a in seen:
            continue
        rounded = a in hedged or a in ks or a % 100 == 0
        if rounded and _near(a, seen):
            continue
        out.append(a)
    return sorted(set(out))


STAY = re.compile(r"\b(stays?|remains?)\b", re.I)


def gold_figure_present(q, t):
    """Chapter 38's gold check with its Exercise 3 done: for a what-if
    whose right answer is "no change", "your refund would stay
    $2,010" (or "remain") counts as saying so. W05 is the only
    zero-gold question in the fifty. Same name as Chapter 38's check,
    so failed-check lists read the same."""
    from chapters.ch38_eval_foundations import checks as c38
    ok = c38.gold_figure_present(q, t)
    if ok is False and q["gold"] == 0 and STAY.search(t.final or ""):
        return True
    return ok


def checks42():
    """Chapter 38's checks with the repaired gold check in place."""
    from chapters.ch38_eval_foundations import checks as c38
    return [gold_figure_present if c is c38.gold_figure_present else c
            for c in c38.CHECKS]
