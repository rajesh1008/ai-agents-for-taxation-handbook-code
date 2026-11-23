"""Retention for the records an AI-assisted return leaves behind
(Chapter 60).

Each record class has a clock (what date starts it), a period, and a
basis. Disposal is refused while a legal hold covers the record's
client and tax year. Text that carries return information is kept for
a shorter period than the hash-only ledger row that proves it existed:
after its period the text is redacted and the row stays.

Bases (Chapter 60 sources): IRC 6501(a) three-year assessment period,
6501(e) six years for a substantial omission, 6501(c) no limit for a
false return or no return; IRC 6107(b) preparer's copy or list of
returns for three years after the close of the return period; IRS
Publication 1345, Form 8879 kept three years from the return due date
or the IRS received date, whichever is later; Circular 230 10.28
return of client records on request. The periods themselves are
Ashgrove's policy choices on those bases.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, Iterable, List, Optional, Tuple


def add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:              # 29 February
        return d.replace(year=d.year + years, day=28)


@dataclass(frozen=True)
class Rule:
    cls: str
    clock: str              # 'filed' | 'later_of_due_filed' | 'created'
    #                         | 'disposal' (property: the return for the
    #                         year the asset is disposed of)
    years: Optional[float]  # None = while in use (see 'until')
    action: str             # 'delete' | 'redact_text'
    basis: str


POLICY: Dict[str, Rule] = {r.cls: r for r in (
    Rule("ledger_row", "filed", 7, "delete",
         "Covers 6501(e) six years with a year's margin"),
    Rule("prompt_text", "filed", 3, "redact_text",
         "Workpaper text; 6501(a) three years; row kept as proof"),
    Rule("lineage", "filed", 7, "delete",
         "Explains every figure for the life of the return's statute"),
    Rule("review_record", "filed", 7, "delete",
         "Who approved and signed what, Chapter 58"),
    Rule("form_8879", "later_of_due_filed", 3, "delete",
         "IRS Publication 1345"),
    Rule("trace_ops", "created", 13 / 12, "delete",
         "Operational spans, no content: one season plus a month"),
    Rule("gold_set_run", "created", 7, "delete",
         "Model approvals behind the ladder, Chapters 57 and 59"),
    Rule("basis_record", "disposal", 7, "delete",
         "Property records until the period of limitations expires for "
         "the year of disposal (IRS guidance); 7 years from that "
         "return's filing"),
)}


@dataclass(frozen=True)
class Item:
    cls: str
    client: str
    tax_year: int
    filed: Optional[date]
    created: date
    due: Optional[date] = None
    disposal_filed: Optional[date] = None   # basis records only


@dataclass(frozen=True)
class Hold:
    client: str
    years: Tuple[int, ...]
    reason: str
    placed: date
    released: Optional[date] = None

    def covers(self, it: Item, today: date) -> bool:
        live = self.placed <= today and (self.released is None
                                         or today < self.released)
        return live and it.client == self.client and \
            it.tax_year in self.years


def expires(it: Item) -> date:
    r = POLICY[it.cls]
    if r.clock == "disposal":
        if it.disposal_filed is None:       # asset still held
            return date.max
        start = it.disposal_filed
    elif r.clock == "created":
        start = it.created
    elif r.clock == "later_of_due_filed":
        start = max(d for d in (it.due, it.filed, it.created) if d)
    else:
        start = it.filed or it.created
    whole = int(r.years)
    d = add_years(start, whole)
    extra_days = round((r.years - whole) * 365)
    return date.fromordinal(d.toordinal() + extra_days)


def decide(it: Item, today: date, holds: Iterable[Hold]) -> str:
    """'keep', 'hold' or the rule's action."""
    if today < expires(it):
        return "keep"
    if any(h.covers(it, today) for h in holds):
        return "hold"
    return POLICY[it.cls].action


def erasure(it: Item, today: date, holds: Iterable[Hold]) -> str:
    """A data subject's erasure request. Where retention is required by
    law the record is kept and its use restricted (GDPR Art. 17(3)(b);
    India DPDP Act 2023 s.8(7)); otherwise it is erased now."""
    if decide(it, today, holds) in ("keep", "hold"):
        return "restrict"
    return "erase"
