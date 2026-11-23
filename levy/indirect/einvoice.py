"""EN 16931 business rules, a subset, on a semantic invoice.

Rule IDs and wording are from the CEN/TC 434 validation artefacts,
release validation-1.3.17 (12 Oct 2026 UTC), file
EN16931-model.sch (copy in chapters/ch27_indirect_agents/sources).
The invoice is a dict keyed by business-term IDs (BT-n, BG-n), so a
UBL or CII parser can feed it. Only the rules listed in RULES are
checked; passing them is not conformance to the standard.

VAT category codes (UNCL 5305): S standard, AE reverse charge,
K intra-community supply.
"""
import re
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List

Z = Decimal("0")

RULES = {
 "BR-01": "Specification identifier (BT-24) present",
 "BR-02": "Invoice number (BT-1) present",
 "BR-05": "Invoice currency code (BT-5) present",
 "BR-06": "Seller name (BT-27) present",
 "BR-16": "At least one invoice line (BG-25)",
 "BR-CO-04": "Each line has a VAT category code (BT-151)",
 "BR-CO-09": "VAT identifiers have an ISO 3166-1 alpha-2 prefix",
 "BR-CO-10": "BT-106 = sum of line net amounts (BT-131)",
 "BR-CO-11": "BT-107 = sum of document allowances (BT-92)",
 "BR-CO-12": "BT-108 = sum of document charges (BT-99)",
 "BR-CO-13": "BT-109 = sum BT-131 - BT-107 + BT-108",
 "BR-CO-14": "BT-110 = sum of VAT category tax amounts (BT-117)",
 "BR-CO-15": "BT-112 = BT-109 + BT-110",
 "BR-CO-16": "BT-115 = BT-112 - BT-113 + BT-114",
 "BR-CO-17": "BT-117 = BT-116 x BT-119 / 100, two decimals",
 "BR-S-02": "Standard-rated line needs a seller VAT ID or tax reg.",
 "BR-S-08": "S breakdown taxable amount per rate = lines+charges"
            "-allowances at that rate",
 "BR-AE-02": "Reverse-charge line needs seller and buyer IDs",
 "BR-AE-05": "Reverse-charge line VAT rate is 0",
 "BR-AE-08": "AE breakdown taxable amount = AE lines etc.",
 "BR-AE-09": "AE breakdown tax amount is 0",
 "BR-AE-10": "AE breakdown has an exemption reason code or text",
 "BR-IC-02": "Intra-community line needs seller VAT ID and buyer "
             "VAT ID",
 "BR-IC-08": "K breakdown taxable amount = K lines etc.",
 "BR-IC-09": "K breakdown tax amount is 0",
 "BR-IC-10": "K breakdown has an exemption reason code or text",
 "BR-IC-11": "K invoice has delivery date (BT-72) or period (BG-14)",
 "BR-IC-12": "K invoice has deliver-to country (BT-80)",
}


def _d(x) -> Decimal:
    return Decimal(str(x)) if x not in (None, "") else Z


def _r2(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _sum(items, amt, cat_key=None, cat=None, rate_key=None,
         rate=None):
    s = Z
    for it in items:
        if cat_key and it.get(cat_key) != cat:
            continue
        if rate_key and _d(it.get(rate_key)) != rate:
            continue
        s += _d(it.get(amt))
    return s


def validate(inv: Dict) -> List[str]:
    """Return the IDs of the rules in RULES that the invoice breaks,
    in RULES order."""
    bad = set()
    lines = inv.get("BG-25", [])
    allw = inv.get("BG-20", [])
    chg = inv.get("BG-21", [])
    brk = inv.get("BG-23", [])
    for bt, rule in (("BT-24", "BR-01"), ("BT-1", "BR-02"),
                     ("BT-5", "BR-05"), ("BT-27", "BR-06")):
        if not str(inv.get(bt, "")).strip():
            bad.add(rule)
    if not lines:
        bad.add("BR-16")
    if any(not l.get("BT-151") for l in lines):
        bad.add("BR-CO-04")
    for bt in ("BT-31", "BT-63", "BT-48"):
        v = str(inv.get(bt, "") or "")
        if v and not re.match(r"^[A-Z]{2}", v):
            bad.add("BR-CO-09")
    net = _sum(lines, "BT-131")
    if _d(inv.get("BT-106")) != net:
        bad.add("BR-CO-10")
    if _d(inv.get("BT-107")) != _sum(allw, "BT-92"):
        bad.add("BR-CO-11")
    if _d(inv.get("BT-108")) != _sum(chg, "BT-99"):
        bad.add("BR-CO-12")
    if _d(inv.get("BT-109")) != (net - _d(inv.get("BT-107"))
                                 + _d(inv.get("BT-108"))):
        bad.add("BR-CO-13")
    if _d(inv.get("BT-110")) != _sum(brk, "BT-117"):
        bad.add("BR-CO-14")
    if _d(inv.get("BT-112")) != (_d(inv.get("BT-109"))
                                 + _d(inv.get("BT-110"))):
        bad.add("BR-CO-15")
    if _d(inv.get("BT-115")) != (_d(inv.get("BT-112"))
                                 - _d(inv.get("BT-113"))
                                 + _d(inv.get("BT-114"))):
        bad.add("BR-CO-16")
    for b in brk:
        if _d(b.get("BT-117")) != _r2(_d(b.get("BT-116"))
                                      * _d(b.get("BT-119")) / 100):
            bad.add("BR-CO-17")
    cats = {l.get("BT-151") for l in lines}
    seller_id = inv.get("BT-31") or inv.get("BT-32") or inv.get(
        "BT-63")
    if "S" in cats and not seller_id:
        bad.add("BR-S-02")
    for b in brk:
        c, rate = b.get("BT-118"), _d(b.get("BT-119"))
        if c == "S":
            want = (_sum(lines, "BT-131", "BT-151", "S", "BT-152", rate)
                    + _sum(chg, "BT-99", "BT-102", "S", "BT-103", rate)
                    - _sum(allw, "BT-92", "BT-95", "S", "BT-96", rate))
            if _d(b.get("BT-116")) != want:
                bad.add("BR-S-08")
        for code, pre in (("AE", "BR-AE"), ("K", "BR-IC")):
            if c != code:
                continue
            want = (_sum(lines, "BT-131", "BT-151", code)
                    - _sum(allw, "BT-92", "BT-95", code)
                    + _sum(chg, "BT-99", "BT-102", code))
            if _d(b.get("BT-116")) != want:
                bad.add(f"{pre}-08")
            if _d(b.get("BT-117")) != Z:
                bad.add(f"{pre}-09")
            if not (b.get("BT-121") or b.get("BT-120")):
                bad.add(f"{pre}-10")
    if "AE" in cats:
        if not (seller_id and (inv.get("BT-48") or inv.get("BT-47"))):
            bad.add("BR-AE-02")
        if any(l.get("BT-151") == "AE" and _d(l.get("BT-152")) != Z
               for l in lines):
            bad.add("BR-AE-05")
    if "K" in cats:
        if not ((inv.get("BT-31") or inv.get("BT-63"))
                and inv.get("BT-48")):
            bad.add("BR-IC-02")
    if any(b.get("BT-118") == "K" for b in brk):
        if not (inv.get("BT-72") or inv.get("BG-14")):
            bad.add("BR-IC-11")
        if not inv.get("BT-80"):
            bad.add("BR-IC-12")
    return [r for r in RULES if r in bad]
