"""Core facts for an individual return (Part I scope: wages, interest, dividends, children)."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from decimal import Decimal
from enum import Enum
from typing import List
from .money import D, ZERO


class FilingStatus(str, Enum):
    SINGLE = "single"
    MFJ = "married_filing_jointly"
    MFS = "married_filing_separately"
    HOH = "head_of_household"
    QSS = "qualifying_surviving_spouse"


@dataclass
class W2:
    employer: str
    wages: Decimal            # box 1
    federal_withholding: Decimal  # box 2


@dataclass
class Form1099INT:
    payer: str
    interest: Decimal         # box 1


@dataclass
class Form1099DIV:
    payer: str
    ordinary_dividends: Decimal   # box 1a
    qualified_dividends: Decimal  # box 1b (part of 1a)


@dataclass
class Dependent:
    first_name: str
    age_at_year_end: int
    has_valid_ssn: bool = True
    months_lived_with_taxpayer: int = 12

    def is_ctc_qualifying_child(self) -> bool:
        # Simplified test used in Part I: under 17, valid SSN, lived with taxpayer > half the year.
        return self.age_at_year_end < 17 and self.has_valid_ssn and self.months_lived_with_taxpayer > 6


@dataclass
class TaxpayerCase:
    case_id: str
    tax_year: int
    filing_status: FilingStatus
    primary_age: int
    spouse_age: int | None = None
    primary_blind: bool = False
    spouse_blind: bool = False
    w2s: List[W2] = field(default_factory=list)
    interest: List[Form1099INT] = field(default_factory=list)
    dividends: List[Form1099DIV] = field(default_factory=list)
    dependents: List[Dependent] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["filing_status"] = self.filing_status.value
        return _jsonable(d)

    @staticmethod
    def from_dict(d: dict) -> "TaxpayerCase":
        return TaxpayerCase(
            case_id=d["case_id"], tax_year=d["tax_year"],
            filing_status=FilingStatus(d["filing_status"]),
            primary_age=d["primary_age"], spouse_age=d.get("spouse_age"),
            primary_blind=d.get("primary_blind", False), spouse_blind=d.get("spouse_blind", False),
            w2s=[W2(w["employer"], D(w["wages"]), D(w["federal_withholding"])) for w in d.get("w2s", [])],
            interest=[Form1099INT(i["payer"], D(i["interest"])) for i in d.get("interest", [])],
            dividends=[Form1099DIV(x["payer"], D(x["ordinary_dividends"]), D(x["qualified_dividends"])) for x in d.get("dividends", [])],
            dependents=[Dependent(**x) for x in d.get("dependents", [])],
        )


def _jsonable(x):
    if isinstance(x, Decimal):
        return str(x)
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_jsonable(v) for v in x]
    return x
