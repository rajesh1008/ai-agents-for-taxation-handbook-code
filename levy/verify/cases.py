"""Cases: names, years, reporters and who won (Chapter 36).

A case citation has a name, a year and a reporter or neutral citation,
and a fabricated one usually gets one of them right. The registry holds
only cases the firm has checked, from saved sources, with the outcome
where the source states it. Lookups return:

  RESOLVED           name, year and citation agree with a held case
  CITATION_ELSEWHERE the reporter citation exists but belongs to
                     another case (Buckeye Trust's (2018) 14 SCC 452)
  NAME_NEAR_MISS     a held case shares the surname but differs in
                     first name or year (Harber's "David Perrin")
  NOT_HELD           nothing held matches; pull it before citing

The outcome is returned with the case so the entailment check can test
a sentence such as "the taxpayer succeeded" against it.
"""
import re
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class Case:
    name: str
    citation: str
    year: int           # 0 where the saved source gives none
    outcome: str
    source: str


CASES = [
    Case("Christine Perrin v HMRC", "[2018] UKUT 156 (TCC)", 2018,
         "taxpayer lost at the FTT and the UT",
         "Harber [17(2)], [20(4)]; citation: 2 Hare Court note"),
    Case("Richard Baker v HMRC", "[2018] UKFTT 763 (TC)", 2018,
         "taxpayer lost", "Harber [17(1)], [20(4)(b)]"),
    Case("Freiberga v HMRC", "[2014] UKFTT 746 (TC)", 2014,
         "not stated in the saved extract", "Harber [20(4)]"),
    Case("Harber v HMRC", "[2023] UKFTT 1007 (TC)", 2023,
         "appeal dismissed; penalty upheld", "Harber, heading and [4]"),
    Case("K. Subba Rao v State of Telangana", "(2018) 14 SCC 452", 2018,
         "not stated in the saved extract", "Mint, on Buckeye Trust"),
    Case("CIT v Raman Chettiar", "57 ITR 232 (SC)", 0,
         "subject: a return filed under a defective notice; a Hindu "
         "undivided family", "Mint, on Buckeye Trust"),
]
# year 0: not stated in the saved extract.


def norm_citation(c: str) -> str:
    """'[2023] UKFTT 01007 (TC)' and '[2023] UKFTT 1007 (TC)' match."""
    c = " ".join((c or "").split())
    return re.sub(r"\b0+(\d)", r"\1", c)


def _surname(name: str) -> str:
    first = re.split(r"\s+v\.?\s+", name)[0]
    return first.split()[-1].lower() if first.split() else ""


def _first(name: str) -> str:
    first = re.split(r"\s+v\.?\s+", name)[0].split()
    return first[0].lower() if len(first) > 1 else ""


def lookup(name: str = "", citation: str = "",
           year: Optional[int] = None) -> Tuple[str, Optional[Case]]:
    c = norm_citation(citation)
    if c:
        hit = next((k for k in CASES if norm_citation(k.citation) == c),
                   None)
        if hit:
            if name and _surname(name) != _surname(hit.name):
                return "CITATION_ELSEWHERE", hit
            return "RESOLVED", hit
    if name:
        same = [k for k in CASES if _surname(k.name) == _surname(name)]
        for k in same:
            first_ok = not _first(name) or _first(name) == _first(k.name)
            year_ok = year is None or not k.year or year == k.year
            if first_ok and year_ok and not c:
                return "RESOLVED", k
        if same:
            return "NAME_NEAR_MISS", same[0]
    return "NOT_HELD", None
