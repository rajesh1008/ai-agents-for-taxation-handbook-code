"""Checks inside one document and across documents.

A check never fixes a value. It returns findings that name the fields
involved, so the router can send exactly those fields to a person. A
passing check also matters: it corroborates the fields it touched.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from levy.core.money import D, cents
from levy.documents.schema import schema, check_box12

SS_BASE = {2025: D("176100"), 2026: D("184500")}
SS_RATE, MED_RATE, ADDL_RATE = D("0.062"), D("0.0145"), D("0.009")
ADDL_THRESHOLD = D("200000")
ELECTIVE = {"D", "E", "F", "G", "S"}     # pre-tax deferrals left out of box 1


@dataclass
class Finding:
    check: str
    ok: bool
    fields: tuple
    message: str
    severity: str = "fail"        # fail | warn | info


def _have(ex, *names):
    return all(ex.value(n) is not None for n in names)


def w2_internal(ex, tol: Decimal = D("1.00")) -> list:
    out = []
    yr = ex.revision
    if _have(ex, "ss_wages", "ss_tax"):
        exp = cents(ex.value("ss_wages") * SS_RATE)
        ok = abs(exp - ex.value("ss_tax")) <= tol
        out.append(Finding("ss_tax_rate", ok, ("ss_wages", "ss_tax"),
                           f"box 4 {ex.value('ss_tax')} vs 6.2% of box 3 = {exp}"))
    if _have(ex, "ss_wages"):
        ok = ex.value("ss_wages") <= SS_BASE[yr]
        out.append(Finding("ss_wage_base", ok, ("ss_wages",),
                           f"box 3 {ex.value('ss_wages')} vs {yr} wage base "
                           f"{SS_BASE[yr]}"))
    if _have(ex, "medicare_wages", "medicare_tax"):
        w = ex.value("medicare_wages")
        exp = cents(w * MED_RATE) + cents(max(D(0), w - ADDL_THRESHOLD) * ADDL_RATE)
        ok = abs(exp - ex.value("medicare_tax")) <= tol
        out.append(Finding("medicare_rate", ok, ("medicare_wages", "medicare_tax"),
                           f"box 6 {ex.value('medicare_tax')} vs 1.45% of box 5"
                           f" plus 0.9% over 200,000 = {exp}"))
    if _have(ex, "ss_wages", "medicare_wages"):
        w3, w5 = ex.value("ss_wages"), ex.value("medicare_wages")
        ok = w3 <= w5 and (w3 == w5 or w3 == SS_BASE[yr])
        out.append(Finding("box3_vs_box5", ok, ("ss_wages", "medicare_wages"),
                           f"box 3 {w3} should equal box 5 {w5} unless capped "
                           f"at {SS_BASE[yr]}", "warn"))
    if _have(ex, "wages", "medicare_wages"):
        gap = ex.value("medicare_wages") - ex.value("wages")
        deferrals = sum((a for c, a in ex.box12 if c in ELECTIVE), D(0))
        ok = gap == deferrals
        out.append(Finding("box1_gap", ok, ("wages", "medicare_wages"),
                           f"box 5 - box 1 = {gap}; box 12 deferrals = "
                           f"{deferrals}" + ("" if ok else "; other pre-tax "
                           "items (e.g. section 125) or a misread"), "warn"))
    for msg in check_box12(schema(ex.form, ex.revision), ex.box12):
        out.append(Finding("box12_code", False, ("box12",), msg))
    return out


def w2_vs_paystub(ex, stub) -> list:
    """Final pay stub of the year against the W-2 (stub is an Extraction
    of schema PAYSTUB or a synth.PayStub)."""
    g = lambda k: getattr(stub, k) if hasattr(stub, k) else stub.value(k)
    out = []
    if _have(ex, "wages"):
        exp = g("ytd_gross") - (g("ytd_401k") or D(0)) - (getattr(stub, "ytd_125", D(0)) or D(0))
        out.append(Finding("stub_box1", ex.value("wages") == exp, ("wages",),
                           f"box 1 {ex.value('wages')} vs stub gross - 401(k)"
                           f" - section 125 = {exp}"))
    import re as _re
    norm = lambda x: _re.sub(r"[^a-z0-9]", "", str(x).lower())
    for f, k in (("employee_name", "employee_name"),
                 ("employer_name", "employer_name")):
        if _have(ex, f) and g(k):
            ok = norm(ex.value(f)) == norm(g(k))
            out.append(Finding(f"stub_{f}", ok, (f,),
                               f"W-2 {f} {ex.value(f)!r} vs payroll record "
                               f"{g(k)!r}"))
    for f, k in (("employer_ein", "ein"), ("employee_ssn_last4", "ssn_last4")):
        if _have(ex, f) and getattr(stub, k, ""):
            ok = str(ex.value(f)) == getattr(stub, k)
            out.append(Finding(f"record_{f}", ok, (f,),
                               f"W-2 {f} {ex.value(f)} vs record {getattr(stub, k)}"))
    if _have(ex, "wages"):
        for f in ("state_wages", "local_wages"):
            if _have(ex, f):
                ok = ex.value(f) == ex.value("wages")
                out.append(Finding(f"{f}_eq_box1", ok, (f, "wages"),
                                   f"{f} {ex.value(f)} vs box 1 "
                                   f"{ex.value('wages')} (Indiana starts "
                                   "from federal wages for these staff)"))
    for f, k, label in (("fed_withholding", "ytd_fed", "federal"),
                        ("ss_tax", "ytd_ss", "social security"),
                        ("medicare_tax", "ytd_medicare", "Medicare"),
                        ("state_withholding", "ytd_state", "state"),
                        ("local_withholding", "ytd_local", "county")):
        if _have(ex, f) and getattr(stub, k, None) is not None:
            ok = ex.value(f) == g(k)
            out.append(Finding(f"stub_{f}", ok, (f,),
                               f"W-2 {f} {ex.value(f)} vs stub YTD {label} {g(k)}"))
    return out


def w2_vs_transcript(ex, transcript_row: dict) -> list:
    """Wage and Income transcript row (what the employer filed) against
    the client's copy. Available for the current year from mid-February
    and complete only when every payer has filed."""
    out = []
    for f in ("wages", "fed_withholding"):
        if _have(ex, f) and f in transcript_row:
            ok = ex.value(f) == transcript_row[f]
            out.append(Finding(f"transcript_{f}", ok, (f,),
                               f"client copy {ex.value(f)} vs IRS transcript"
                               f" {transcript_row[f]}"))
    return out


def corroborated(findings) -> set:
    return {f for x in findings if x.ok and x.severity == "fail" for f in x.fields}


def implicated(findings) -> set:
    return {f for x in findings if not x.ok for f in x.fields}


def rsu_basis_gap(lots, vests) -> list:
    """Form 1099-B lots for shares from equity awards granted after 2013
    usually show basis without the compensation income already taxed on
    the W-2 (Regs. 1.6045-1(m)); a zero or tiny basis on an RSU lot is a
    finding, never a fact to copy. lots: [(description, basis)];
    vests: {award_prefix: fmv_per_share}."""
    out = []
    for desc, basis in lots:
        for award, fmv in vests.items():
            if award in desc and (basis is None or basis == 0):
                out.append(Finding("rsu_basis", False, ("cost_basis",),
                                   f"{desc}: 1099-B basis {basis}; vest FMV "
                                   f"{fmv}/share was taxed as wages"))
    return out


def consolidated_totals(lots, summary: dict) -> list:
    """A consolidated 1099 prints a summary of proceeds and basis by
    Form 8949 category (A, B, D, E ...) and then the lots. The lots a
    reader extracted must add up to the summary, category by category;
    a gap means a lot was missed, read twice or misread.
    lots: [(category, proceeds, basis)]; summary: {category: (proceeds,
    basis)}."""
    out = []
    totals = {}
    for cat, proceeds, basis in lots:
        p, b = totals.get(cat, (D(0), D(0)))
        totals[cat] = (p + proceeds, b + (basis or D(0)))
    for cat in sorted(set(totals) | set(summary)):
        got = totals.get(cat, (D(0), D(0)))
        want = summary.get(cat, (D(0), D(0)))
        ok = got == want
        out.append(Finding(f"summary_{cat}", ok, ("proceeds", "cost_basis"),
                           f"category {cat}: lots {got[0]}/{got[1]} vs "
                           f"summary {want[0]}/{want[1]}"))
    return out
