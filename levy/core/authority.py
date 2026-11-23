"""Authorities, provisions and tax periods (Chapter 3).

A provision is a value (a rate, a threshold, an amount) asserted by an
authority for a tax year. resolve() picks the provision that governs a
question as of a date: highest-ranked authority first, then the most
recently issued. Commentary is never authority on its own.
"""
from dataclasses import dataclass, field
from datetime import date
from enum import IntEnum
from typing import Any, Iterable, List, Optional


class AuthorityKind(IntEnum):
    """Lower number = higher in the hierarchy (Figure 3.3)."""
    CONSTITUTION = 1
    STATUTE = 2              # includes treaties
    REGULATION = 3           # delegated legislation
    BINDING_GUIDANCE = 4     # rev. rulings/procs, CBDT circulars, ...
    CASE = 5
    OFFICIAL_GUIDANCE = 6    # publications, instructions, manuals
    COMMENTARY = 7           # not authority


@dataclass(frozen=True)
class Authority:
    cite: str
    kind: AuthorityKind
    jurisdiction: str
    issued: date


@dataclass(frozen=True)
class Provision:
    key: str
    tax_year: str
    value: Any
    authority: Authority


class NoAuthority(LookupError):
    """Raised when nothing but commentary (or nothing) supports a key."""


@dataclass
class Resolution:
    key: str
    tax_year: str
    as_of: date
    value: Any
    governing: Provision
    superseded: List[Provision] = field(default_factory=list)
    ignored_commentary: List[Provision] = field(default_factory=list)

    def explain(self) -> str:
        a = self.governing.authority
        lines = [f"{self.key} for {self.tax_year} as of {self.as_of}: "
                 f"{self.value} ({a.cite}, {a.kind.name.lower()})"]
        for p in self.superseded:
            lines.append(f"  supersedes {p.value} "
                         f"({p.authority.cite})")
        for p in self.ignored_commentary:
            lines.append(f"  ignores {p.value} "
                         f"({p.authority.cite}: commentary)")
        return "\n".join(lines)


def resolve(provisions: Iterable[Provision], key: str, tax_year: str,
            as_of: date, jurisdiction: Optional[str] = None
            ) -> Resolution:
    cands = [p for p in provisions
             if p.key == key and p.tax_year == tax_year
             and p.authority.issued <= as_of
             and (jurisdiction is None
                  or p.authority.jurisdiction == jurisdiction)]
    commentary = [p for p in cands
                  if p.authority.kind == AuthorityKind.COMMENTARY]
    real = [p for p in cands
            if p.authority.kind != AuthorityKind.COMMENTARY]
    if not real:
        raise NoAuthority(f"no authority for {key} {tax_year} "
                          f"as of {as_of}")
    real.sort(key=lambda p: (p.authority.kind,
                             -p.authority.issued.toordinal()))
    gov = real[0]
    others = [p for p in real[1:] if p.value != gov.value]
    return Resolution(key, tax_year, as_of, gov.value, gov, others,
                      [p for p in commentary if p.value != gov.value])


def period_for(d: date, jurisdiction: str) -> str:
    """Individual income-tax year containing date d."""
    j = jurisdiction.upper()
    if j == "US":
        return f"TY{d.year}"
    if j == "IN":                               # 1 April - 31 March
        start = d.year if d.month >= 4 else d.year - 1
        return f"FY{start}-{str(start + 1)[2:]}"
    if j == "UK":                               # 6 April - 5 April
        after = (d.month, d.day) >= (4, 6)
        start = d.year if after else d.year - 1
        return f"{start}-{str(start + 1)[2:]}"
    if j == "AU":                               # 1 July - 30 June
        start = d.year if d.month >= 7 else d.year - 1
        return f"{start}-{str(start + 1)[2:]}"
    raise ValueError(f"unknown jurisdiction {jurisdiction}")
