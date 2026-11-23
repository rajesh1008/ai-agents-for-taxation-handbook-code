"""Business rules as code, each one named after the public rule it models.

US rules check Levy's household-facts artefact. They are modelled on
the IRS's published 1040 Business Rules for Tax Year 2014 (v2014v4.0)
and Publication 1436 (Rev. 10-2026); the current MeF rules are
distributed through e-Services and are not reproduced here. Levy's
rule IDs carry an "L-" prefix so nobody mistakes them for IRS rules.
GST rules check an IRN invoice dict and follow the "Validations" list
on the NIC Generate IRN page. Sources are in
chapters/ch37_schema_gates/sources.

Every rule returns a list of Finding. A finding is either an ERROR
(the artefact is wrong) or a NEEDS_FACT (a fact the artefact needs is
missing); the gate treats the two differently.
"""
import math
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Callable, Dict, List, Optional

ERROR, NEEDS_FACT = "ERROR", "NEEDS_FACT"


@dataclass(frozen=True)
class Finding:
    rule: str
    kind: str
    path: str
    message: str


@dataclass(frozen=True)
class Rule:
    id: str
    modelled_on: str
    text: str
    check: Callable[[dict], List[Finding]]


# -------------------------------------------------------------- US
SSN = re.compile(r"^(\d{3})-(\d{2})-(\d{4})$")


def ssn_valid(ssn: str, env: str = "test") -> bool:
    """test: Pub 1436, 4th and 5th digits "00" (R0000-129-01).
    production: SSA, area not 000, 666 or 900-999 (randomization page).
    A test SSN is never valid in production and the reverse."""
    m = SSN.match(ssn or "")
    if not m:
        return False
    area, group, _ = m.groups()
    if env == "test":
        return group == "00"
    a = int(area)
    return a not in (0, 666) and a < 900 and group != "00"


def _deps(h):
    return h.get("dependents") or []


def _ssns(h):
    p = (h.get("primary") or {}).get("ssn")
    s = (h.get("spouse") or {}).get("ssn") if h.get("spouse") else None
    return p, s


def _r_primary(env):
    def f(h):
        p, _ = _ssns(h)
        if p is None:
            return [Finding("L-R0000-129", NEEDS_FACT, "primary/ssn",
                            "primary SSN not given")]
        if not ssn_valid(p, env):
            return [Finding("L-R0000-129", ERROR, "primary/ssn",
                            f"primary SSN not valid for {env}")]
        return []
    return f


def _r_spouse_valid(env):
    def f(h):
        _, s = _ssns(h)
        if s is not None and not ssn_valid(s, env):
            return [Finding("L-R0000-130", ERROR, "spouse/ssn",
                            f"spouse SSN not valid for {env}")]
        return []
    return f


def _r_mfj_spouse(h):
    if h.get("filing_status") != "mfj":
        return []
    sp = h.get("spouse")
    if not sp:
        return [Finding("L-F1040-007", NEEDS_FACT, "spouse",
                        "joint return with no spouse")]
    if sp.get("ssn") is None:
        return [Finding("L-F1040-007", NEEDS_FACT, "spouse/ssn",
                        "joint return: spouse SSN not given")]
    return []


def _r_hoh_person(h):
    if h.get("filing_status") == "hoh" and not _deps(h):
        return [Finding("L-F1040-003", NEEDS_FACT, "dependents",
                        "head of household with no qualifying person")]
    return []


def _r_qss_child(h):
    if h.get("filing_status") != "qss":
        return []
    kids = [d for d in _deps(h) if d.get("relationship") in
            ("son", "daughter", "stepchild", "foster child")]
    if not kids:
        return [Finding("L-F1040-015", ERROR, "dependents",
                        "qualifying surviving spouse needs a dependent "
                        "child")]
    return []


def _r_dep_valid(env):
    def f(h):
        out = []
        for i, d in enumerate(_deps(h)):
            if d.get("ssn") is None:
                out.append(Finding("L-F1040-010", NEEDS_FACT,
                                   f"dependents/{i}/ssn",
                                   f"no SSN for {d.get('name')}"))
            elif not ssn_valid(d["ssn"], env):
                out.append(Finding("L-F1040-010", ERROR,
                                   f"dependents/{i}/ssn",
                                   f"dependent SSN not valid for {env}"))
        return out
    return f


def _r_dep_unique(h):
    seen, out = {}, []
    for i, d in enumerate(_deps(h)):
        s = d.get("ssn")
        if s is None:
            continue
        if s in seen:
            out.append(Finding("L-F1040-011", ERROR, f"dependents/{i}/ssn",
                               f"same SSN as dependent {seen[s]}"))
        seen.setdefault(s, i)
    return out


def _r_dep_not_filer(h):
    p, s = _ssns(h)
    return [Finding("L-F1040-012", ERROR, f"dependents/{i}/ssn",
                    "dependent SSN equals a filer's SSN")
            for i, d in enumerate(_deps(h))
            if d.get("ssn") is not None and d["ssn"] in (p, s)]


def placeholder_ssn(ssn: str) -> bool:
    """Area 000 or serial 0000: never issued (SSA), so a number like
    000-00-0000 is a stand-in for "unknown". Publication 1436 places no
    restriction on test SSNs beyond the group digits, so the test rule
    alone accepts it (Experiment 1)."""
    m = SSN.match(ssn or "")
    return bool(m) and (m.group(1) == "000" or m.group(3) == "0000")


def _r_placeholder(h):
    out = []
    people = [("primary", h.get("primary"))]
    if h.get("spouse"):
        people.append(("spouse", h["spouse"]))
    people += [(f"dependents/{i}", d) for i, d in enumerate(_deps(h))]
    for path, p in people:
        if placeholder_ssn((p or {}).get("ssn")):
            out.append(Finding("L-SSN-PLACEHOLDER", NEEDS_FACT,
                               f"{path}/ssn", "placeholder SSN: treat as "
                               "not given"))
    return out


def us_rules(env: str = "test", levy_rules: bool = False) -> List[Rule]:
    extra = [Rule("L-SSN-PLACEHOLDER", "SSA randomization (Levy rule)",
                  "An SSN with area 000 or serial 0000 is a placeholder",
                  _r_placeholder)] if levy_rules else []
    return extra + [
        Rule("L-R0000-129", "R0000-129-01 (Pub 1436)",
             "Primary SSN must be valid for the environment",
             _r_primary(env)),
        Rule("L-R0000-130", "R0000-130-01 (Pub 1436)",
             "Spouse SSN, if present, must be valid for the environment",
             _r_spouse_valid(env)),
        Rule("L-F1040-007", "F1040-007 (TY2014)",
             "Married filing jointly needs the spouse's SSN",
             _r_mfj_spouse),
        Rule("L-F1040-003", "F1040-003-01 (TY2014)",
             "Head of household needs a qualifying person", _r_hoh_person),
        Rule("L-F1040-015", "F1040-015 (TY2014)",
             "Qualifying surviving spouse needs a dependent child",
             _r_qss_child),
        Rule("L-F1040-010", "F1040-010-02 (TY2014)",
             "Each dependent SSN must be in the valid range",
             _r_dep_valid(env)),
        Rule("L-F1040-011", "F1040-011-01 (TY2014)",
             "Dependent SSNs must be unique", _r_dep_unique),
        Rule("L-F1040-012", "F1040-012-01 (TY2014)",
             "A dependent SSN must not be a filer's SSN", _r_dep_not_filer),
    ]


# ------------------------------------------------------------- GST
def tolerance(calculated) -> tuple:
    """NIC: minimum is the rupee part of the calculated value minus one
    rupee; maximum is the value rounded up to the next rupee plus one."""
    c = Decimal(str(calculated))
    return Decimal(math.floor(c)) - 1, Decimal(math.ceil(c)) + 1


def within(passed, calculated) -> bool:
    """An absent optional value counts as zero. (The first version
    raised on None, and the gate stopped every invoice without a cess
    total: fail-closed, as designed, and wrong.)"""
    lo, hi = tolerance(calculated)
    return lo <= Decimal(str(passed or 0)) <= hi


def _d(x) -> Decimal:
    return Decimal(str(x or 0))


def _inter(inv) -> bool:
    t = inv.get("TranDtls", {})
    if t.get("SupTyp", "B2B") != "B2B" or t.get("IgstOnIntra") == "Y":
        return True
    return (inv.get("SellerDtls", {}).get("Stcd") !=
            inv.get("BuyerDtls", {}).get("Pos"))


def _g(rule, path, msg):
    return Finding(rule, ERROR, path, msg)


def _gst_version(inv):
    return [] if inv.get("Version") == "1.1" else [
        _g("GST-VERSION", "Version", "Version must be '1.1'")]


def _gst_no_irn(inv):
    return [_g("GST-NO-IRN", "Irn", "IRN must not be sent")] \
        if inv.get("Irn") else []


def _gst_docno(inv):
    no = str(inv.get("DocDtls", {}).get("No", ""))
    return [_g("GST-DOCNO", "DocDtls/No",
               "document number starts with 0, / or -")] \
        if no[:1] in ("0", "/", "-") else []


def _gst_date(inv, earliest=date(2025, 4, 1)):
    dt = str(inv.get("DocDtls", {}).get("Dt", ""))
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", dt)
    if not m:
        return [_g("GST-DATE", "DocDtls/Dt", "date not DD/MM/YYYY")]
    d = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    return [_g("GST-DATE", "DocDtls/Dt",
               "IRN requests dated before 01/04/2025 are rejected")] \
        if d < earliest else []


def _gst_state(inv):
    out = []
    exp = inv.get("TranDtls", {}).get("SupTyp", "").startswith("EXP")
    for party in ("SellerDtls", "BuyerDtls"):
        p = inv.get(party, {})
        g, st = str(p.get("Gstin", "")), str(p.get("Stcd", ""))
        if g == "URP" or (party == "BuyerDtls" and exp):
            continue
        if g[:2] != st.zfill(2):
            out.append(_g("GST-STATE", f"{party}/Stcd",
                          f"GSTIN state {g[:2]} != state code {st}"))
    return out


def _gst_export(inv):
    if not inv.get("TranDtls", {}).get("SupTyp", "").startswith("EXP"):
        return []
    b = inv.get("BuyerDtls", {})
    bad = [k for k, v in (("Gstin", "URP"), ("Stcd", "96"),
                          ("Pos", "96"), ("Pin", 999999))
           if str(b.get(k)) != str(v)]
    return [_g("GST-EXPORT", "BuyerDtls",
               "export needs Gstin URP, Stcd 96, Pos 96, Pin 999999; "
               "wrong: " + ", ".join(bad))] if bad else []


def _gst_items(inv):
    items = inv.get("ItemList") or []
    out = []
    if not 1 <= len(items) <= 1000:
        out.append(_g("GST-ITEMS", "ItemList", "1 to 1000 items"))
    sl = [str(i.get("SlNo", "")) for i in items]
    if any(not s.isdigit() for s in sl) or len(set(sl)) != len(sl):
        out.append(_g("GST-ITEMS", "ItemList/SlNo",
                      "serial numbers must be numeric and unique"))
    for n, i in enumerate(items):
        if len(re.sub(r"\D", "", str(i.get("HsnCd", "")))) < 4:
            out.append(_g("GST-HSN", f"ItemList/{n}/HsnCd",
                          "HSN needs at least 4 digits"))
    return out


def _gst_item_sums(inv):
    out, inter = [], _inter(inv)
    for n, i in enumerate(inv.get("ItemList") or []):
        p = f"ItemList/{n}"
        ass = _d(i.get("TotAmt")) - _d(i.get("Discount"))
        if not within(i.get("AssAmt"), ass):
            out.append(_g("GST-ITEM-SUM", p + "/AssAmt",
                          f"taxable value {i.get('AssAmt')} != {ass}"))
        rate = _d(i.get("GstRt")) / 100
        if inter:
            want = {"IgstAmt": _d(i.get("AssAmt")) * rate,
                    "CgstAmt": 0, "SgstAmt": 0}
        else:
            half = _d(i.get("AssAmt")) * rate / 2
            want = {"IgstAmt": 0, "CgstAmt": half, "SgstAmt": half}
        wop = inv.get("TranDtls", {}).get("SupTyp") in ("EXPWOP",
                                                         "SEZWOP")
        for k, v in want.items():
            if wop and k == "IgstAmt" and _d(i.get(k)) == 0:
                continue  # NIC: zero IGST on EXPWOP/SEZWOP not checked
            if not within(i.get(k), v):
                out.append(_g("GST-TAX-TYPE" if v == 0 or
                              _d(i.get(k)) == 0 else "GST-ITEM-SUM",
                              f"{p}/{k}", f"{k} {i.get(k)} != {v}"))
        tot = sum(_d(i.get(k)) for k in (
            "AssAmt", "CgstAmt", "SgstAmt", "IgstAmt", "CesAmt",
            "StateCesAmt", "CesNonAdvlAmt", "StateCesNonAdvlAmt",
            "OthChrg"))
        if not within(i.get("TotItemVal"), tot):
            out.append(_g("GST-ITEM-SUM", p + "/TotItemVal",
                          f"item total {i.get('TotItemVal')} != {tot}"))
    return out


def _gst_totals(inv):
    items, v, out = inv.get("ItemList") or [], inv.get("ValDtls", {}), []
    pairs = {"AssVal": ["AssAmt"], "CgstVal": ["CgstAmt"],
             "SgstVal": ["SgstAmt"], "IgstVal": ["IgstAmt"],
             "CesVal": ["CesAmt", "CesNonAdvlAmt"],
             "StCesVal": ["StateCesAmt", "StateCesNonAdvlAmt"]}
    for tot, keys in pairs.items():
        calc = sum(_d(i.get(k)) for i in items for k in keys)
        if not within(v.get(tot), calc):
            out.append(_g("GST-TOTALS", f"ValDtls/{tot}",
                          f"{tot} {v.get(tot)} != {calc}"))
    r = _d(v.get("RndOffAmt"))
    if not Decimal("-99.99") <= r <= Decimal("99.99"):
        out.append(_g("GST-ROUNDOFF", "ValDtls/RndOffAmt",
                      "round-off must be between -99.99 and 99.99"))
    calc = (sum(_d(i.get("TotItemVal")) for i in items) -
            _d(v.get("Discount")) + _d(v.get("OthChrg")) + r)
    if not within(v.get("TotInvVal"), calc):
        out.append(_g("GST-TOTALS", "ValDtls/TotInvVal",
                      f"invoice total {v.get('TotInvVal')} != {calc}"))
    return out


def gst_rules() -> List[Rule]:
    V = "NIC Generate IRN validations"
    return [
        Rule("GST-VERSION", V, "Version is '1.1'", _gst_version),
        Rule("GST-NO-IRN", V, "IRN is not passed in the request",
             _gst_no_irn),
        Rule("GST-DOCNO", V, "Document number not starting 0, / or -",
             _gst_docno),
        Rule("GST-DATE", V, "Document date from 01/04/2025", _gst_date),
        Rule("GST-STATE", V, "GSTIN's first two digits match state code",
             _gst_state),
        Rule("GST-EXPORT", V, "Export: URP, 96, 999999, POS 96",
             _gst_export),
        Rule("GST-ITEMS", V, "1-1000 items, numeric unique SlNo, HSN 4+",
             _gst_items),
        Rule("GST-ITEM-SUM", V, "Item values add up, tax by place of "
             "supply", _gst_item_sums),
        Rule("GST-TOTALS", V, "Invoice totals add up within tolerance",
             _gst_totals),
    ]


def run(rules: List[Rule], obj: dict) -> List[Finding]:
    out: List[Finding] = []
    for r in rules:
        try:
            out.extend(r.check(obj))
        except Exception as e:  # a rule that crashes fails closed
            out.append(Finding(r.id, ERROR, "", f"rule raised "
                               f"{type(e).__name__}: {e}"))
    return out
