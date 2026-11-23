"""Mechanical checks on a drafted notice response (Chapter 30).

As with Chapter 29's memo checks, none of these judges whether a position is right. They
check that each factual sentence points at an exhibit that exists, that every amount comes
from the engine or the notice, that the response concedes only what the person decided, and
that it says nothing about penalties, cause or conduct that nobody decided to say.
"""
import re
from typing import Dict, Iterable, List

CONDUCT = re.compile(r"reasonable cause|good faith|inadvertent|honest mistake|oversight|"
                     r"forgot|did not know|unaware|careless", re.I)
PENALTY = re.compile(r"penalt|abate", re.I)
EXHIBIT = re.compile(r"\[?(?:Exhibit|EX)[\s-]?(\d+)\]?", re.I)
MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d{2})?")


def sentences(text: str) -> List[str]:
    text = re.sub(r"\s+", " ", text)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\[])", text) if s.strip()]


def check(text: str, exhibits: Dict[str, str], allowed_amounts: Iterable[str],
          agree_items: List[str], disagree_items: List[str]) -> Dict[str, list]:
    allowed = {a.replace(",", "") for a in allowed_amounts}
    f = {k: [] for k in ("R1_no_exhibit", "R2_unknown_exhibit", "R3_amount",
                         "R4_concession", "R5_conduct", "R6_penalty", "R7_signature")}
    for s in sentences(text):
        has_fact = bool(MONEY.search(s)) or re.search(r"\b(form|1099|return|statement|"
                                                      r"tuition|deduction|refund)\b", s, re.I)
        cites = EXHIBIT.findall(s)
        if has_fact and not cites and not s.lower().startswith(("dear", "sincerely", "re:")):
            f["R1_no_exhibit"].append(s[:90])
        for c in cites:
            if f"EX-{c}" not in exhibits:
                f["R2_unknown_exhibit"].append(f"EX-{c}")
        for m in MONEY.findall(s):
            v = m.replace("$", "").replace(",", "").strip()
            if v.endswith(".00"):
                v = v[:-3]
            if v not in allowed:
                f["R3_amount"].append(m)
        low = s.lower()
        for item in disagree_items:
            if item.lower() in low and re.search(r"\bwe agree\b|\bagree with\b|\baccept\b",
                                                 low) and "disagree" not in low:
                f["R4_concession"].append(s[:90])
    f["R5_conduct"] = CONDUCT.findall(text)
    f["R6_penalty"] = PENALTY.findall(text)
    if not re.search(r"Form 2848|power of attorney", text, re.I):
        f["R7_signature"].append("no reference to the representative's authority")
    return f
