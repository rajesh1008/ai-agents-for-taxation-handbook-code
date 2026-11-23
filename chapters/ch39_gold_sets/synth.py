"""Synthetic taxpayers that exercise the rules (Chapter 39).

Ashgrove-51 was drawn to look like the firm's clients. A gold set also
needs cases chosen to sit on the rules' edges: one dollar either side of
every bracket, the Tax Table limit, the capital gain rate thresholds,
the child tax credit phase-out and the refundable credit's floor and
cap. This module builds those cases for TY2025 and measures which rule
regions a case set reaches.

No case here describes a person. Names are generated labels.
"""
from decimal import Decimal
from typing import Dict, List, Set, Tuple

from levy.core.models import TaxpayerCase
from levy.rules import ty2025 as E
from levy.rules.ty2025 import FS
from levy.core.money import ZERO

D = Decimal

STATUS_NAME = {FS.SINGLE: "single", FS.MFJ: "married_filing_jointly",
               FS.HOH: "head_of_household",
               FS.MFS: "married_filing_separately",
               FS.QSS: "qualifying_surviving_spouse"}


TAG = {FS.SINGLE: "SGL", FS.MFJ: "MFJ", FS.HOH: "HOH", FS.MFS: "MFS",
       FS.QSS: "QSS"}


def _case(cid, status, wages, interest=0, qd=0, kids=(), others=0,
          withholding=0):
    deps = [{"first_name": f"K{i}", "age_at_year_end": a,
             "has_valid_ssn": True, "months_lived_with_taxpayer": 12}
            for i, a in enumerate(kids)]
    deps += [{"first_name": f"O{i}", "age_at_year_end": 19,
              "has_valid_ssn": True, "months_lived_with_taxpayer": 12}
             for i in range(others)]
    return {"case_id": cid, "tax_year": 2025,
            "filing_status": STATUS_NAME[status], "primary_age": 40,
            "spouse_age": 40 if status == FS.MFJ else None,
            "primary_blind": False, "spouse_blind": False,
            "w2s": [{"employer": "Synthetic Co", "wages": str(wages),
                     "federal_withholding": str(withholding)}],
            "interest": ([{"payer": "Bank", "interest": str(interest)}]
                         if interest else []),
            "dividends": ([{"payer": "Fund", "ordinary_dividends": str(qd),
                            "qualified_dividends": str(qd)}] if qd else []),
            "dependents": deps}


def boundary_cases() -> List[dict]:
    """Cases one dollar either side of each TY2025 threshold."""
    out = []
    statuses = [FS.SINGLE, FS.MFJ, FS.HOH, FS.MFS, FS.QSS]
    for st in statuses:
        std = int(E.STANDARD_DEDUCTION[st])
        tag = TAG[st]
        uppers = [int(u) for u, _ in E.BRACKETS[st][:-1]]
        for u in uppers:
            for d in (-1, 0, 1):
                out.append(_case(f"B-{tag}-BR{u}{d:+d}", st, u + d + std))
        for ti in (99_999, 100_000, 100_001):           # Tax Table limit
            out.append(_case(f"B-{tag}-TT{ti}", st, ti + std))
        z, f = (int(x) for x in E.CG_THRESHOLDS[st])
        for thr in (z, f):                               # QDCG thresholds
            for d in (-1, 0, 1):
                # 10,000 of qualified dividends, ordinary income chosen so
                # taxable income lands on the threshold
                out.append(_case(f"B-{tag}-CG{thr}{d:+d}", st,
                                 thr + d + std - 10_000, qd=10_000))
    # MFS with dependants is outside the Part I engine, so its phase-out
    # threshold can't be reached; edges() reports it as unreached.
    for st in (FS.SINGLE, FS.MFJ, FS.HOH, FS.QSS):
        tag = TAG[st]
        start = int(E.CTC_PHASEOUT_START.get(st, E.CTC_PHASEOUT_DEFAULT))
        for d in (-1, 0, 1, 999, 1000, 1001):           # phase-out steps
            out.append(_case(f"B-{tag}-PO{start}{d:+d}", st, start + d,
                             kids=(8,)))
        for earned in (2_499, 2_500, 2_501, 8_000, 13_833, 13_834):
            out.append(_case(f"B-{tag}-AC{earned}", st, earned, kids=(8,)))
    for age in (16, 17):                                 # child age limit
        out.append(_case(f"B-HOH-AGE{age}", FS.HOH, 40_000, kids=(age,)))
    return out


def interior_cases() -> List[dict]:
    """One case in the middle of every bracket, so a wrong rate or a
    bracket copied from another status moves the tax by dollars, not
    cents. Plus one case deep in the 15% and 20% capital gain bands."""
    out = []
    for st in STATUS_NAME:
        std = int(E.STANDARD_DEDUCTION[st])
        lower = 0
        for i, (u, _) in enumerate(E.BRACKETS[st]):
            u = int(u) if i < len(E.BRACKETS[st]) - 1 else lower * 2
            mid = (lower + u) // 2
            out.append(_case(f"I-{TAG[st]}-B{i + 1}-{mid}", st, mid + std))
            lower = u
        z, f = (int(x) for x in E.CG_THRESHOLDS[st])
        for ti, qd in (((z + f) // 2, 40_000), (f + 50_000, 100_000)):
            out.append(_case(f"I-{TAG[st]}-QD{ti}", st, ti + std - qd,
                             qd=qd))
    return out


def _exact(inp: dict, field: str) -> Decimal:
    """The engine's figure before its final whole-dollar rounding.
    Tax: the rate schedule on taxable income, or the capital gain
    worksheet's line 23 (whose line 22 is already whole dollars).
    The refundable credit: 15% of earned income over the floor."""
    c = TaxpayerCase.from_dict(inp)
    r = E.compute(c)
    if field == "actc_refundable":
        return max(ZERO, r.wages - E.ACTC_EARNED_FLOOR) * E.ACTC_RATE
    for step in r.trace:
        if step["step"] == "QDCG worksheet":
            return (D(step["taxed_at_15"]) * D("0.15")
                    + D(step["taxed_at_20"]) * D("0.20")
                    + D(step["tax_on_ordinary"]))
    return E.rate_schedule_tax(r.taxable_income, c.filing_status)


def _near_half(make, offsets, field, width) -> List[dict]:
    """Find a case whose exact figure ends just below .50 and one that
    ends on or just above it. A rule wrong by a few cents flips one of
    them to the next whole dollar; a whole-dollar gold set sees nothing
    of the error anywhere else."""
    found = {}
    for d in offsets:
        c = make(d)
        frac = _exact(c, field) % 1
        if D("0.50") - width <= frac < D("0.50") and "lo" not in found:
            found["lo"] = c
        if D("0.50") <= frac < D("0.50") + width and "hi" not in found:
            found["hi"] = c
        if len(found) == 2:
            break
    return list(found.values())


def rounding_cases() -> List[dict]:
    """Rounding-sensitive cases beside each edge where the engine uses
    exact arithmetic: brackets at or above the Tax Table limit, the
    capital gain thresholds and the refundable credit's floor. The
    window is the change in rate at the edge: an edge one dollar out
    moves the exact figure by exactly that much."""
    out = []
    for st in STATUS_NAME:
        std = int(E.STANDARD_DEDUCTION[st])
        tag = TAG[st]
        br = E.BRACKETS[st]
        for i, (u, rate) in enumerate(br[:-1]):
            u = int(u)
            if u < int(E.TAX_TABLE_LIMIT):
                continue
            w = br[i + 1][1] - rate
            for side in (1, -1):
                out += _near_half(
                    lambda d: _case(f"R-{tag}-BR{u}{side * d:+d}", st,
                                    u + side * d + std),
                    range(1, 400), "tax", w)
        z, f = (int(x) for x in E.CG_THRESHOLDS[st])
        for thr, w in ((z, D("0.15")), (f, D("0.05"))):
            for side in (1, -1):
                out += _near_half(
                    lambda d: _case(f"R-{tag}-CG{thr}{side * d:+d}", st,
                                    thr + side * d + std - 10_000,
                                    qd=10_000),
                    range(1, 400), "tax", w)
    out += _near_half(lambda d: _case(f"R-SGL-AC{2500 + d}", FS.SINGLE,
                                      2500 + d, kids=(8,)),
                      range(1, 60), "actc_refundable", E.ACTC_RATE)
    return out


def regions(inp: dict) -> Set[Tuple[str, str]]:
    """The rule regions a case reaches in the TY2025 engine."""
    c = TaxpayerCase.from_dict(inp)
    r = E.compute(c)
    st = c.filing_status
    ti, qd = r.taxable_income, r.qualified_dividends
    out = {("status", st.value)}
    rate = "0"
    lower = Decimal(0)
    for upper, rt in E.BRACKETS[st]:
        if ti > lower:
            rate = str(rt)
        lower = upper
    out.add(("top_rate", rate))
    if ti <= 0:
        out.add(("method", "none"))
    elif qd > 0:
        out.add(("method", "qdcg"))
        z, f = E.CG_THRESHOLDS[st]
        zone = "0" if ti <= z else ("15" if ti <= f else "20")
        out.add(("qdcg_top_zone", zone))
    elif ti < E.TAX_TABLE_LIMIT:
        out.add(("method", "table"))
    else:
        out.add(("method", "worksheet"))
    kids = sum(d.is_ctc_qualifying_child() for d in c.dependents)
    others = len(c.dependents) - kids
    gross = E.CTC_PER_CHILD * kids + E.ODC_PER_DEPENDENT * others
    if gross:
        got = r.ctc_odc_nonrefundable + r.actc_refundable
        start = E.CTC_PHASEOUT_START.get(st, E.CTC_PHASEOUT_DEFAULT)
        phased = r.agi > start
        out.add(("credit", "phased" if phased else "full"))
        if r.actc_refundable:
            earned_cap = (r.wages - E.ACTC_EARNED_FLOOR) * E.ACTC_RATE
            cap = E.ACTC_PER_CHILD_CAP * kids
            out.add(("actc", "capped" if r.actc_refundable >= cap
                     else ("earned" if r.actc_refundable >= int(earned_cap)
                           else "remaining_credit")))
        elif kids:
            out.add(("actc", "none"))
        out.add(("credit_used", "all" if got >= gross else "part"))
    if others:
        out.add(("odc", "yes"))
    return out


def coverage(cases: List[dict]) -> Dict[str, object]:
    reached: Set[Tuple[str, str]] = set()
    for c in cases:
        reached |= regions(c)
    return {"regions": sorted("=".join(x) for x in reached),
            "count": len(reached)}


def thresholds() -> List[Tuple[str, str, int]]:
    """(status, kind, amount) for every TY2025 threshold the engine uses,
    measured on taxable income (brackets, Tax Table, QDCG) or AGI
    (phase-out) or wages (refundable credit floor and cap)."""
    out = []
    for st in STATUS_NAME:
        for u, _ in E.BRACKETS[st][:-1]:
            out.append((st.value, "bracket", int(u)))
        out.append((st.value, "tax_table", int(E.TAX_TABLE_LIMIT)))
        for x in E.CG_THRESHOLDS[st]:
            out.append((st.value, "qdcg", int(x)))
        out.append((st.value, "ctc_phaseout",
                    int(E.CTC_PHASEOUT_START.get(st, E.CTC_PHASEOUT_DEFAULT))))
    out.append(("any", "actc_floor", int(E.ACTC_EARNED_FLOOR)))
    return out


def edges(cases: List[dict], width: int = 1) -> Dict[str, int]:
    """How many thresholds have a case within `width` dollars on both
    sides (the measure that matters for off-by-one rules)."""
    pts = []
    for inp in cases:
        r = E.compute(TaxpayerCase.from_dict(inp))
        st = inp["filing_status"]
        pts.append((st, int(r.taxable_income), int(r.agi), int(r.wages),
                    bool(inp["dependents"])))
    hit = 0
    near = 0
    th = thresholds()
    for st, kind, t in th:
        vals = []
        for s, ti, agi, w, kids in pts:
            if st != "any" and s != st:
                continue
            if kind in ("bracket", "tax_table", "qdcg"):
                vals.append(ti)
            elif kind == "ctc_phaseout" and kids:
                vals.append(agi)
            elif kind == "actc_floor" and kids:
                vals.append(w)
        below = any(t - width <= v < t for v in vals)
        at_or_above = any(t <= v <= t + width for v in vals)
        hit += below and at_or_above
        near += any(abs(v - t) <= 1000 for v in vals)
    return {"thresholds": len(th), "both_sides_within_1": hit,
            "any_case_within_1000": near}
