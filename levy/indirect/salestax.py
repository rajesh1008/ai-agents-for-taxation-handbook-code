"""US sales and use tax: economic nexus, sourcing, taxability, exemption certificates, rate.

Deliberately small. Parameters dated 15 Nov 2026 (IST); check each state's site before use.
- Economic nexus after South Dakota v. Wayfair (2018): prior- or current-year sales into the
  state above a threshold (some states also count transactions). Thresholds below are the
  2025 values for eight states; any other state raises OutOfScope rather than guess.
  Indiana removed its 200-transaction test from 1 July 2024; New York requires BOTH
  $500,000 and 100 transactions. Illinois and Texas count "or more"; the others "exceed".
  Measurement periods (prior or current calendar year, rolling 12 months) differ and are
  not modelled: the caller supplies the period's sales.
- Sourcing: over-the-counter sales are sourced to the store; shipped goods to the destination
  (SSUTA s.310). Intrastate shipments from origin-sourcing states are not modelled.
- Taxability: a few product categories under the Streamlined Sales and Use Tax Agreement
  (SSUTA) definitions for SST member states (IN, MI, OH): "food and food ingredients" are
  exempt in these states; "prepared food" (sold heated, mixed by the seller, or with eating
  utensils provided by the seller) is taxable; bakery items sold without utensils are not
  prepared food. Other states' food rules raise OutOfScope.
- Rates: state rate only. Where local taxes exist, the result carries local_rate_required.
"""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import List, Optional

from ..core.money import D, ZERO, cents
from ..rules.ty2025 import OutOfScope

# state: (sales threshold, transaction threshold or None, "or" / "and")
NEXUS = {
    "IN": (D(100000), None, "or"),
    "MI": (D(100000), 200, "or"),
    "OH": (D(100000), 200, "or"),
    "IL": (D(100000), 200, "or"),
    "CA": (D(500000), None, "or"),
    "TX": (D(500000), None, "or"),
    "NY": (D(500000), 100, "and"),
    "FL": (D(100000), None, "or"),
}
STATE_RATE = {"IN": D("0.07"), "MI": D("0.06"), "OH": D("0.0575"), "IL": D("0.0625"),
              "CA": D("0.0725"), "TX": D("0.0625"), "NY": D("0.04"), "FL": D("0.06")}
AT_LEAST = {"IL", "TX"}                         # threshold met at "or more"
HAS_LOCAL = {"OH", "IL", "CA", "TX", "NY", "FL"}
SST_MEMBERS = {"IN", "MI", "OH"}                       # of the eight modelled
ORIGIN_INTRASTATE = {"TX", "OH", "IL", "CA"}           # not modelled: refuse
RESALE_FORMS = {
    "IN": {"ST-105", "SST F0003"}, "MI": {"Form 3372", "SST F0003"},
    "OH": {"STEC B", "STEC U", "SST F0003"}, "IL": {"CRT-61"}, "CA": {"CDTFA-230"},
    "TX": {"01-339"}, "NY": {"ST-120"}, "FL": {"Annual Resale Certificate"},
}


def has_nexus(state: str, sales: Decimal, transactions: int = 0,
              physical_presence: bool = False) -> bool:
    if physical_presence:
        return True
    if state not in NEXUS:
        raise OutOfScope(f"{state}: economic nexus threshold not in Levy's table")
    amount, count, rule = NEXUS[state]
    if state in AT_LEAST:                       # "or more" states
        over_amount = sales >= amount
        over_count = count is not None and transactions >= count
    else:                                       # "exceeds" states
        over_amount = sales > amount
        over_count = count is not None and transactions > count
    if rule == "and":
        return over_amount and over_count
    return over_amount or over_count


@dataclass
class Certificate:
    buyer: str
    state: str
    form: str
    reason: str                 # "resale", "manufacturing", ...
    buyer_id: str
    signed: bool = True
    expires: Optional[date] = None


def certificate_status(c: Certificate, state: str, reason: str, on: date) -> str:
    """VALID, INVALID (with reason) or REVIEW (form Levy does not know for the state)."""
    if not c.signed:
        return "INVALID: unsigned"
    if not c.buyer_id:
        return "INVALID: no buyer registration number"
    if c.reason != reason:
        return f"INVALID: certificate is for {c.reason}, sale claimed as {reason}"
    if c.expires and on > c.expires:
        return f"INVALID: expired {c.expires.isoformat()}"
    if c.state not in (state, "SST") and c.form != "SST F0003":
        return f"INVALID: issued for {c.state}, sale sourced to {state}"
    if c.form not in RESALE_FORMS.get(state, set()):
        return "REVIEW: form not in Levy's list for this state"
    return "VALID"


@dataclass
class Line:
    description: str
    amount: Decimal
    category: str               # "tpp", "bakery_item", "prepared_food", "hot_beverage", "food"
    utensils: bool = False
    exemption_reason: str = ""  # e.g. "resale"


@dataclass
class Determination:
    taxable: bool
    state: str
    rate: Optional[Decimal]
    tax: Decimal
    reason: str
    local_rate_required: bool = False
    needs: List[str] = field(default_factory=list)


def source(seller_state: str, ship_to: Optional[str], store_state: Optional[str]) -> str:
    if ship_to is None:
        return store_state
    if ship_to == seller_state and ship_to in ORIGIN_INTRASTATE:
        raise OutOfScope(f"{ship_to}: intrastate origin sourcing not modelled")
    return ship_to


def taxable_category(state: str, line: Line) -> (bool, str):
    if line.category == "tpp":
        return True, "tangible personal property"
    if state not in SST_MEMBERS:
        raise OutOfScope(f"{state}: food taxability rules not modelled")
    if line.category == "bakery_item":
        if line.utensils:
            return True, "bakery item sold with eating utensils: prepared food"
        return False, "bakery item without utensils: food and food ingredients, exempt"
    if line.category in ("prepared_food", "hot_beverage"):
        return True, "prepared food (mixed or heated by the seller)"
    if line.category == "food":
        return False, "food and food ingredients, exempt"
    raise OutOfScope(f"category {line.category!r} not modelled")


def determine(line: Line, seller_state: str, nexus_states: set, ship_to: Optional[str] = None,
              store_state: Optional[str] = None, certificate: Optional[Certificate] = None,
              on: date = date(2026, 10, 15)) -> Determination:
    st = source(seller_state, ship_to, store_state)
    if st not in nexus_states:
        return Determination(False, st, None, ZERO, f"no nexus in {st}: no duty to collect "
                             "(the buyer may owe use tax)")
    taxable, why = taxable_category(st, line)
    if not taxable:
        return Determination(False, st, ZERO, ZERO, why)
    if line.exemption_reason:
        if certificate is None:
            return Determination(True, st, STATE_RATE[st], cents(line.amount * STATE_RATE[st]),
                                 f"{why}; exemption claimed but no certificate on file",
                                 st in HAS_LOCAL, ["exemption certificate"])
        status = certificate_status(certificate, st, line.exemption_reason, on)
        if status == "VALID":
            return Determination(False, st, ZERO, ZERO, f"exempt: {line.exemption_reason}, "
                                 f"certificate {certificate.form} valid")
        return Determination(True, st, STATE_RATE[st], cents(line.amount * STATE_RATE[st]),
                             f"{why}; certificate {status}", st in HAS_LOCAL,
                             ["valid exemption certificate"] if status.startswith("INVALID")
                             else ["reviewer: certificate form"])
    rate = STATE_RATE[st]
    return Determination(True, st, rate, cents(line.amount * rate), why, st in HAS_LOCAL)
