"""Facts for a TY2025 household return. Every amount is Decimal; every fact has a source."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import List, Optional

from ..core.models import FilingStatus, Dependent
from ..core.money import ZERO


@dataclass
class W2Full:
    employer: str
    owner: str                   # "primary" | "spouse"
    wages: Decimal               # box 1
    fed_withholding: Decimal     # box 2
    medicare_wages: Decimal      # box 5
    medicare_withheld: Decimal   # box 6 (includes any Additional Medicare withheld)
    state_withholding: Decimal = ZERO   # box 17
    local_withholding: Decimal = ZERO   # box 19
    box14: dict = field(default_factory=dict)   # e.g. {"RSU": Decimal}


@dataclass
class Lot1099B:
    """One sale reported by a broker on Form 1099-B (or 1099-DA for digital assets)."""
    description: str
    acquired: Optional[date]
    sold: date
    proceeds: Decimal
    reported_basis: Optional[Decimal]     # None = not reported to the IRS
    form: str = "1099-B"                  # or "1099-DA"
    source: str = ""


@dataclass
class VestRecord:
    """Employer/broker supplemental statement: shares vested and value taxed as wages."""
    grant: str
    vest_date: date
    shares: Decimal
    fmv_per_share: Decimal


@dataclass
class BasisRecord:
    """Taxpayer-kept basis for an asset the broker did not report (e.g. pre-2026 crypto)."""
    description: str
    acquired: date
    basis: Decimal
    source: str


@dataclass
class Rental:
    address: str
    placed_in_service: date
    building_basis: Decimal          # cost less land, plus improvements
    rents: Decimal
    expenses: dict                   # Schedule E lines 5-19
    prior_suspended_loss: Decimal = ZERO
    active_participation: bool = True
    # capital improvements depreciated separately from their own
    # placed-in-service date: list of (cost, date)
    improvements: list = field(default_factory=list)


@dataclass
class Itemized:
    mortgage_interest: Decimal = ZERO      # Form 1098, main home
    real_estate_tax: Decimal = ZERO        # main home
    state_local_income_tax: Decimal = ZERO # paid in the year (withholding + estimates)
    charity_cash: Decimal = ZERO


@dataclass
class Household:
    case_id: str
    filing_status: FilingStatus
    primary_age: int
    spouse_age: Optional[int]
    w2s: List[W2Full]
    interest: Decimal = ZERO
    ordinary_dividends: Decimal = ZERO
    qualified_dividends: Decimal = ZERO
    sales: List[Lot1099B] = field(default_factory=list)
    vests: List[VestRecord] = field(default_factory=list)
    basis_records: List[BasisRecord] = field(default_factory=list)
    rentals: List[Rental] = field(default_factory=list)
    itemized: Itemized = field(default_factory=Itemized)
    dependents: List[Dependent] = field(default_factory=list)
    care_expenses: Decimal = ZERO
    care_qualifying_persons: int = 0
    heat_pump_cost: Decimal = ZERO
    heat_pump_qmid: str = ""
    qualified_529_distribution: Decimal = ZERO
    qualified_529_expenses: Decimal = ZERO
    other_income: Decimal = ZERO        # Schedule 1 line 8z (e.g. 1099-MISC box 3); not NII
