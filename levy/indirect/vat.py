"""EU and UK VAT: place of supply, the mechanism that collects it, and the UK nine-box return.

EU (Council Directive 2006/112/EC as amended; dated 15 Nov 2026 IST):
- B2B services, general rule (Art. 44): taxed where the customer is established; cross-border,
  the customer self-accounts by reverse charge (Art. 196) and the invoice carries no VAT.
- B2C services, general rule (Art. 45): where the supplier is established; telecom,
  broadcasting and electronic (TBE) services to consumers in another member state are taxed
  where the consumer is (Art. 58), unless the supplier's EU-wide cross-border B2C sales of
  TBE services and distance sales of goods stay within EUR 10,000 (Art. 59c); the One Stop Shop
  (OSS) lets the supplier declare destination VAT in its own member state.
- Goods B2B to another member state, transported there, customer with a valid VAT number:
  exempt intra-Community supply (Art. 138); the customer accounts for acquisition VAT.
- Goods B2C distance sales: destination VAT above the EUR 10,000 threshold (via OSS),
  supplier's VAT below it.
- Exports of goods outside the EU: exempt (Art. 146), with evidence of export.
Many special rules (land, events, passenger transport, hiring of means of transport,
domestic reverse charges) are not modelled and raise OutOfScope.

UK: standard rate 20%; registration when taxable turnover in the last 12 months exceeds
GBP 90,000, or is expected to in the next 30 days alone (from 1 April 2024). Making Tax Digital
for VAT applies to all VAT-registered businesses; returns are due one month and seven days
after the period ends. Boxes 6 to 9 are whole pounds (pence dropped). Boxes 2, 8 and 9 apply only to Northern Ireland goods movements.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN
from typing import Dict, Iterable

from ..core.money import D, ZERO, cents
from ..rules.ty2025 import OutOfScope

EU_STANDARD = {"DE": D("0.19"), "FR": D("0.20"), "NL": D("0.21"), "IT": D("0.22"),
               "ES": D("0.21"), "IE": D("0.23"), "AT": D("0.20"), "BE": D("0.21"),
               "PL": D("0.23")}
EU_THRESHOLD = D(10000)
UK_RATE = D("0.20")
UK_REG_THRESHOLD = D(90000)


@dataclass
class Supply:
    kind: str                       # "goods" or "services"
    supplier: str                   # member state code
    customer: str                   # member state code, or "NON-EU"
    b2b: bool
    customer_vat_valid: bool = False
    tbe: bool = False               # telecom, broadcasting, electronic services
    transported: bool = True        # goods leave the supplier's member state
    eu_b2c_cross_border_ytd: Decimal = ZERO
    special: str = ""               # anything else: refuse


@dataclass
class Treatment:
    taxed_in: str
    mechanism: str
    rate: Decimal
    note: str


def eu_treatment(s: Supply) -> Treatment:
    if s.special:
        raise OutOfScope(f"special place-of-supply rule not modelled: {s.special}")
    for ms in (s.supplier, s.customer):
        if ms != "NON-EU" and ms not in EU_STANDARD:
            raise OutOfScope(f"{ms}: rate not in table")
    domestic = s.customer == s.supplier
    if domestic:
        return Treatment(s.supplier, "domestic VAT", EU_STANDARD[s.supplier], "")
    if s.customer == "NON-EU":
        if s.kind == "goods":
            return Treatment("outside EU", "exempt export (Art. 146)", ZERO,
                             "keep export evidence")
        if s.b2b:
            return Treatment("outside EU", "outside the scope (Art. 44)", ZERO,
                             "evidence the customer is a business abroad")
        return Treatment(s.supplier, "supplier's VAT (Art. 45)", EU_STANDARD[s.supplier],
                         "B2C general rule; TBE and other exceptions not modelled for non-EU")
    over = s.eu_b2c_cross_border_ytd > EU_THRESHOLD
    if s.kind == "services":
        if s.b2b:
            if not s.customer_vat_valid:
                return Treatment(s.supplier, "supplier's VAT: B2B status not evidenced",
                                 EU_STANDARD[s.supplier], "validate VAT number in VIES")
            return Treatment(s.customer, "reverse charge (Art. 44, 196)", ZERO,
                             "invoice without VAT, marked 'reverse charge'; report on EC Sales List")
        if s.tbe and over:
            return Treatment(s.customer, "destination VAT via OSS (Art. 58)",
                             EU_STANDARD[s.customer], "declare in OSS return")
        return Treatment(s.supplier, "supplier's VAT (Art. 45)", EU_STANDARD[s.supplier], "")
    # goods to another member state
    if not s.transported:
        raise OutOfScope("goods not transported: chain and call-off rules not modelled")
    if s.b2b:
        if not s.customer_vat_valid:
            return Treatment(s.supplier, "supplier's VAT: exemption conditions not met",
                             EU_STANDARD[s.supplier], "validate VAT number in VIES; keep "
                             "transport evidence")
        return Treatment(s.customer, "exempt intra-Community supply (Art. 138); customer "
                         "accounts for acquisition VAT", ZERO,
                         "report on EC Sales List; keep transport evidence")
    if over:
        return Treatment(s.customer, "distance sale: destination VAT via OSS",
                         EU_STANDARD[s.customer], "declare in OSS return")
    return Treatment(s.supplier, "distance sale under threshold: supplier's VAT",
                     EU_STANDARD[s.supplier], "")


def uk_registration_required(last_12_months: Decimal, next_30_days: Decimal = ZERO) -> bool:
    return last_12_months > UK_REG_THRESHOLD or next_30_days > UK_REG_THRESHOLD


@dataclass
class UKLine:
    direction: str      # "sale" or "purchase"
    net: Decimal
    vat: Decimal        # VAT charged (sales) or reclaimable (purchases, incl. postponed import VAT)


def uk_nine_box(lines: Iterable[UKLine]) -> Dict[str, Decimal]:
    lines = list(lines)
    b1 = sum((l.vat for l in lines if l.direction == "sale"), ZERO)
    b4 = sum((l.vat for l in lines if l.direction == "purchase"), ZERO)
    b6 = sum((l.net for l in lines if l.direction == "sale"), ZERO)
    b7 = sum((l.net for l in lines if l.direction == "purchase"), ZERO)
    b2 = ZERO
    b3 = b1 + b2
    return {"1": cents(b1), "2": b2, "3": cents(b3), "4": cents(b4), "5": cents(abs(b3 - b4)),
            "6": b6.quantize(D(1), rounding=ROUND_DOWN),
            "7": b7.quantize(D(1), rounding=ROUND_DOWN), "8": ZERO, "9": ZERO,
            "direction": "payable" if b3 >= b4 else "repayable"}
