"""Indiana food taxability from label facts, not from product names.

Sources (checked 16 Nov 2026 IST):
- IC 6-2.5-5-20 (exemption and its exclusions), IC 6-2.5-1-12
  (candy), IC 6-2.5-1-26 (soft drinks).
- Indiana DOR Sales Tax Information Bulletin 29, September 2025
  (45 IR 25-474, posted 15 Oct 2025), including Appendix A and the
  new paragraph on heated bakery items. Copy in
  chapters/ch27_indirect_agents/sources/in_sib29_sep2025.txt.
- SST Indiana taxability matrix codes 40010 (candy), 40015 (dried
  fruit with sweetener) and 40020 (dietary supplements).

The model's job is to read a label into FoodFacts. This module
decides. Facts the label cannot settle stay None, and a None that
the decision needs makes the result REVIEW, never a guess.
"""
from dataclasses import dataclass, asdict
from typing import Optional, Tuple

RATE = "0.07"


@dataclass
class FoodFacts:
    ingested_by_humans: Optional[bool] = None   # pet food, soap: no
    alcoholic: Optional[bool] = None
    tobacco: Optional[bool] = None
    otc_drug: Optional[bool] = None             # Drug Facts label
    supplement_facts_label: Optional[bool] = None
    liquid_beverage: Optional[bool] = None
    sweetened: Optional[bool] = None
    milk_or_substitute: Optional[bool] = None
    juice_over_50pct: Optional[bool] = None
    bars_drops_pieces: Optional[bool] = None
    flour_on_label: Optional[bool] = None
    requires_refrigeration: Optional[bool] = None
    bakery_item: Optional[bool] = None
    heated_by_seller: Optional[bool] = None
    utensils_by_seller: Optional[bool] = None
    mixed_by_seller: Optional[bool] = None
    sold_by_weight_unheated: Optional[bool] = None


FIELDS = list(FoodFacts.__dataclass_fields__)


@dataclass
class Taxability:
    status: str            # TAXABLE, EXEMPT, REVIEW
    category: str
    cite: str
    needs: Tuple[str, ...] = ()


class _Need(Exception):
    def __init__(self, field):
        self.field = field


def _f(facts: FoodFacts, name: str) -> bool:
    v = getattr(facts, name)
    if v is None:
        raise _Need(name)
    return v


def decide_in(facts: FoodFacts) -> Taxability:
    """Indiana sales tax on one food-store item."""
    try:
        return _decide(facts)
    except _Need as n:
        return Taxability("REVIEW", "undetermined",
                          "fact needed before deciding", (n.field,))


def _decide(x: FoodFacts) -> Taxability:
    if not _f(x, "ingested_by_humans"):
        return Taxability("TAXABLE", "not food",
                          "IC 6-2.5-1-20; SIB 29 App. A")
    if _f(x, "alcoholic"):
        return Taxability("TAXABLE", "alcoholic beverage",
                          "IC 6-2.5-5-20(c)(2)")
    if _f(x, "tobacco"):
        return Taxability("TAXABLE", "tobacco",
                          "IC 6-2.5-5-20(c)(7)")
    if _f(x, "otc_drug"):
        return Taxability("TAXABLE", "over-the-counter drug",
                          "SIB 29 App. A")
    if _f(x, "supplement_facts_label"):
        return Taxability("TAXABLE", "dietary supplement",
                          "IC 6-2.5-5-20(c)(8); SST 40020")
    if _f(x, "liquid_beverage"):
        if (_f(x, "sweetened") and not _f(x, "milk_or_substitute")
                and not _f(x, "juice_over_50pct")):
            return _prepared_or(x, Taxability(
                "TAXABLE", "soft drink", "IC 6-2.5-1-26"))
        return _prepared_or(x, Taxability(
            "EXEMPT", "food (beverage)", "IC 6-2.5-5-20(a)"))
    if (_f(x, "sweetened") and _f(x, "bars_drops_pieces")
            and not _f(x, "flour_on_label")
            and not _f(x, "requires_refrigeration")):
        return Taxability("TAXABLE", "candy",
                          "IC 6-2.5-1-12; SST 40010")
    return _prepared_or(x, Taxability(
        "EXEMPT", "food and food ingredients", "IC 6-2.5-5-20(a)"))


def _prepared_or(x: FoodFacts, otherwise: Taxability) -> Taxability:
    """Prepared food overrides an exemption (and keeps a tax)."""
    if _f(x, "utensils_by_seller"):
        return Taxability("TAXABLE", "prepared food (utensils)",
                          "IC 6-2.5-5-20(c)(6)")
    if _f(x, "bakery_item"):
        # SIB 29 (Sep 2025): heat alone does not make a bakery
        # item prepared food; only seller-provided utensils do.
        return Taxability("EXEMPT", "bakery item",
                          "IC 6-2.5-5-20(b)(3); SIB 29 (2025)") \
            if otherwise.status == "EXEMPT" else otherwise
    if _f(x, "heated_by_seller"):
        return Taxability("TAXABLE", "prepared food (heated)",
                          "IC 6-2.5-5-20(c)(4)")
    if _f(x, "mixed_by_seller") and not _f(
            x, "sold_by_weight_unheated"):
        return Taxability("TAXABLE", "prepared food (mixed)",
                          "IC 6-2.5-5-20(c)(5)")
    return otherwise


def facts_from_dict(d: dict) -> FoodFacts:
    """Build FoodFacts from model JSON; unknown keys ignored, only
    true/false accepted, anything else becomes None."""
    out = {}
    for k in FIELDS:
        v = d.get(k)
        out[k] = v if isinstance(v, bool) else None
    return FoodFacts(**out)


def as_dict(f: FoodFacts) -> dict:
    return asdict(f)
