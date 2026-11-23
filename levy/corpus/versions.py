"""Versioning by tax year and effective date (Chapter 14).

Two clocks govern every question about the law:

* the **tax year** the question is about, which decides which version of a
  provision governs (a 2026 return is governed by the law for taxable years
  beginning in 2026, even if it is prepared in 2027); and
* the **knowledge date**, the date as of which we ask what the law was known
  to be. A version enacted after the knowledge date cannot be used, even if
  it applies retroactively to the tax year.

A Version carries both: when it was enacted (or published) and the first and
last taxable years it governs. Retroactive amendments are versions whose
first tax year starts before their enactment date.
"""
import hashlib
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional

from .cite import Cite, from_id


@dataclass(frozen=True)
class Version:
    cite_id: str
    text: str
    enacted: date                  # date the amending act or document took effect as law
    first_year_begins: date        # applies to taxable years beginning on/after this date
    last_year_begins: Optional[date]  # ... and beginning on/before this date (None = open)
    enacted_by: str                # e.g. "Pub. L. 119-21, s.70120"
    source_key: str                # sources.REGISTRY key
    url: str
    retrieved: date

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()

    def governs(self, year_begins: date) -> bool:
        return self.first_year_begins <= year_begins and (
            self.last_year_begins is None or year_begins <= self.last_year_begins)


class NoVersion(LookupError):
    pass


@dataclass
class Answer:
    version: Version
    rejected: List[str] = field(default_factory=list)

    def explain(self) -> str:
        v = self.version
        lines = [f"{v.cite_id}: version enacted {v.enacted} by {v.enacted_by}; "
                 f"governs years beginning {v.first_year_begins}"
                 f"{' to ' + str(v.last_year_begins) if v.last_year_begins else ' onward'}"]
        lines += [f"  rejected: {r}" for r in self.rejected]
        return "\n".join(lines)


class VersionStore:
    def __init__(self):
        self._by_cite: Dict[str, List[Version]] = {}

    def add(self, v: Version) -> None:
        self._by_cite.setdefault(v.cite_id, []).append(v)

    def versions(self, cite_id: str) -> List[Version]:
        return sorted(self._by_cite.get(cite_id, []), key=lambda v: v.enacted)

    def governing(self, cite_id: str, year_begins: date, known_as_of: date) -> Answer:
        """The version that governs a tax year, using only law known on a date.

        Falls back to the nearest ancestor provision that has versions, so a
        question about 164(b)(7)(A)(ii) can be answered from 164(b)(7).
        """
        c: Optional[Cite] = from_id(cite_id)
        while c is not None and c.id not in self._by_cite:
            c = c.parent()
        if c is None:
            raise NoVersion(f"no versions stored for {cite_id} or any ancestor")
        rejected, best = [], None
        for v in self.versions(c.id):
            if v.enacted > known_as_of:
                rejected.append(f"enacted {v.enacted}, after knowledge date {known_as_of}")
            elif not v.governs(year_begins):
                rejected.append(f"{v.enacted_by}: does not govern years beginning {year_begins}")
            elif best is None or v.enacted >= best.enacted:
                if best is not None:
                    rejected.append(f"{best.enacted_by}: superseded by {v.enacted_by}")
                best = v
        if best is None:
            raise NoVersion(f"no version of {c.id} governs years beginning "
                            f"{year_begins} as known on {known_as_of}")
        return Answer(best, rejected)


def calendar_year(y: int) -> date:
    return date(y, 1, 1)
