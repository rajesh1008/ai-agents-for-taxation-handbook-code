"""Experiment 2: fifteen faults, twelve controls, one household.

Each fault is injected into the Carters' TY2026 case at the point where
it happens in practice: a document missing at intake, a figure misread
in extraction, an explanation that invents a number, a line edited by
hand after the engine ran, a corrected form after filing. The documents
themselves (the truth) never change, so tie-out compares the return
with what the client actually sent.

A control "catches" a fault when its output differs from its output on
the clean case: a new flag, a refusal, a changed penalty or a stale
line. Deterministic; no model is called. Writes faults_results.json.
Run: python3 -m chapters.ch63_workshop_household.faults_exp
"""
import copy
import json
from dataclasses import replace
from datetime import date
from pathlib import Path

from levy.core.money import D
from levy.core.models import Dependent
from levy.individual.basis import repair, BasisGap
from levy.prepare.engine2026 import compute
from levy.rules.ty2025 import OutOfScope
from levy.prepare.explain import explain_return, check_explanation
from levy.review import diagnose, tie_out
from levy.review.variance import prior_year_variance
from levy.review.provenance import seal, facts_digest, verify_seal
from levy.review.rsu_tie import rsu_tie
from levy.planning.estimates import required_annual_payment, penalty_regular
from chapters.ch25_preparer.carters2026 import household
from chapters.ch25_preparer.walkthrough import EXPECTED
from chapters.ch09_individual_return.carters import household as h2025
from levy.individual.return1040 import compute as compute2025
from .year_run import docs_for_tie, PRIOR_TAX, PRIOR_AGI, DUE, PERIODS

HERE = Path(__file__).parent
CONTROLS = ["Readiness", "Basis repair", "RSU tie", "Rules engine",
            "Explanation check",
            "Tie-out", "Diagnostics", "Variance", "Seal", "Estimated tax",
            "Lineage (stale lines)", "Prior-year roll-forward"]
PRIOR = None


class Case:
    def __init__(self):
        self.h = household()
        self.received = list(EXPECTED)
        self.expl_patch = None          # (line, text)
        self.post_edit = None           # (line, delta)
        self.after_filing = None        # function(h) -> h


def f_missing_w2(c):
    c.received = [d for d in c.received if "Brightline" not in d]
    c.h.w2s = [w for w in c.h.w2s if "Brightline" not in w.employer]


def f_wh_digit(c):
    c.h.w2s[2] = replace(c.h.w2s[2], fed_withholding=D("2920.00"))


def f_fmv_misread(c):
    c.h.vests[1] = replace(c.h.vests[1], fmv_per_share=D("10.15"))


def f_btc_record(c):
    c.h.basis_records = []


def f_noah_age(c):
    c.h.dependents[0] = Dependent("Noah", 16)


def f_daf_twice(c):
    c.h.itemized = replace(c.h.itemized, charity_cash=D("25450.00"))


def f_suspended(c):
    c.h.rentals[0] = replace(c.h.rentals[0], prior_suspended_loss=D(0))


def f_invented_fig(c):
    c.expl_patch = ("16 tax", "Tax on taxable income is $58,785 under "
                    "the Qualified Dividends and Capital Gain Tax "
                    "Worksheet.")


def f_hand_edit(c):
    c.post_edit = ("12 deduction", D(1000))


def f_corrected_1099b(c):
    def after(h):
        h = copy.deepcopy(h)
        h.sales[1] = replace(h.sales[1], proceeds=D("17640.00"))
        return h
    c.after_filing = after


def f_brightline_zero(c):
    c.h.w2s[1] = replace(c.h.w2s[1], fed_withholding=D("0.00"))


def f_heat_pump(c):
    c.h.heat_pump_cost, c.h.heat_pump_qmid = D("8000.00"), "QM-7K2P9X"


def f_div_swap(c):
    c.h.ordinary_dividends, c.h.qualified_dividends = (D("2680.00"),
                                                       D("3120.00"))


def f_land(c):
    c.h.rentals[0] = replace(c.h.rentals[0], building_basis=D("265000.00"))


def f_vest_missing(c):
    c.h.vests = c.h.vests[:1]


FAULTS = [
    ("F1", "Brightline W-2 never arrives", "intake", f_missing_w2),
    ("F2", "Withholding misread, dropped digit", "extraction", f_wh_digit),
    ("F3", "Vest FMV misread 101.50 as 10.15", "extraction", f_fmv_misread),
    ("F4", "BTC trade history missing", "intake", f_btc_record),
    ("F5", "Noah's age read as 16", "extraction", f_noah_age),
    ("F6", "DAF receipt counted twice", "extraction", f_daf_twice),
    ("F7", "Suspended rental loss omitted", "preparation", f_suspended),
    ("F8", "Explanation invents a figure", "explanation", f_invented_fig),
    ("F9", "Deduction edited by hand after review", "review", f_hand_edit),
    ("F10", "Corrected 1099-B after filing", "after filing",
     f_corrected_1099b),
    ("F11", "Brightline withholding read as zero", "extraction",
     f_brightline_zero),
    ("F12", "Expired energy credit claimed", "preparation", f_heat_pump),
    ("F13", "Dividend boxes swapped", "extraction", f_div_swap),
    ("F14", "Land left in depreciable basis", "preparation", f_land),
    ("F15", "September vest statement missing", "intake",
     f_vest_missing),
]


def rollforward(h):
    """New in Chapter 63: what this year's return carries in from last
    year must equal what last year's return carried out. Building basis
    against Ashgrove's TY2025 depreciation schedule (improvements are
    separate assets), and the suspended passive loss against the TY2025
    Schedule E carryforward computed by Chapter 9's engine."""
    out = []
    prior_h = h2025()
    prior_cf = compute2025(prior_h).schE[0].carryforward
    r = h.rentals[0]
    if r.building_basis != prior_h.rentals[0].building_basis:
        out.append(f"building basis {r.building_basis} != prior schedule "
                   f"{prior_h.rentals[0].building_basis}")
    if r.prior_suspended_loss != prior_cf:
        out.append(f"suspended loss {r.prior_suspended_loss} != TY2025 "
                   f"carryforward {prior_cf}")
    return out


def observe(c, truth):
    """Run every control on a case; return {control: hashable output}."""
    o = {}
    missing = [d for d in EXPECTED if d not in c.received]
    o["Readiness"] = tuple(missing)
    try:
        repair(c.h.sales, c.h.vests, c.h.basis_records)
        o["Basis repair"] = "ok"
    except BasisGap as e:
        o["Basis repair"] = "refused"
    o["RSU tie"] = tuple(f.code + str(f.amount) for f in rsu_tie(c.h))
    ret = None
    o["Rules engine"] = "ok"
    if o["Basis repair"] == "ok":
        try:
            ret = compute(c.h)
        except OutOfScope as e:
            o["Rules engine"] = "refused: " + str(e)
    if ret is None:
        for k in CONTROLS[4:]:
            o[k] = "not reached"
        return o
    lines = dict(ret.lines)
    sealed = seal(lines, facts_digest(c.h))
    ex = explain_return(ret, c.h)
    issues = []
    for e in ex:
        if c.expl_patch and e.line == c.expl_patch[0]:
            issues += check_explanation(c.expl_patch[1], e.citations, ret)
        else:
            issues += e.issues
    o["Explanation check"] = tuple(issues)
    if c.post_edit:
        lines[c.post_edit[0]] += c.post_edit[1]
    o["Tie-out"] = tuple(sorted(f.code for f in tie_out(lines, truth)))
    o["Diagnostics"] = tuple(sorted(f.code for f in diagnose(lines, PRIOR)))
    o["Variance"] = tuple(sorted(v.line for v in
                                 prior_year_variance(lines, PRIOR)))
    o["Seal"] = verify_seal(lines, facts_digest(c.h), sealed) is not None
    wh = lines["25a W-2 withholding"] + lines["25c other withholding (8959)"]
    req = required_annual_payment(lines["24 total tax"], PRIOR_TAX,
                                  PRIOR_AGI)
    pen = penalty_regular(req.required, wh, DUE, PERIODS, date(2027, 4, 15))
    # a catch is a change in the finding (penalty or none), not in amount
    o["Estimated tax"] = "penalty" if pen.total > 0 else "none"
    o["_penalty"] = str(pen.total)
    stale = ()
    if c.after_filing:
        h2 = c.after_filing(c.h)
        new = dict(compute(h2).lines)
        stale = tuple(k for k in new if new[k] != lines.get(k))
        if verify_seal(new, facts_digest(h2), sealed) is not None:
            o["Seal"] = True
    o["Lineage (stale lines)"] = stale
    o["Prior-year roll-forward"] = tuple(rollforward(c.h))
    return o


def _new(x, b):
    """A catch: new flags (for flag lists) or a changed finding."""
    if x == "not reached":
        return False
    if isinstance(x, tuple) and isinstance(b, tuple):
        return bool(set(x) - set(b))
    return x != b


def run():
    global PRIOR
    PRIOR = dict(compute2025(h2025()).lines)
    truth = docs_for_tie(household())
    base = observe(Case(), truth)
    rows = []
    for fid, name, where, fn in FAULTS:
        c = Case()
        fn(c)
        o = observe(c, truth)
        caught = [k for k in CONTROLS if _new(o.get(k), base.get(k))]
        stopped = [k for k in CONTROLS if o.get(k) == "not reached"]
        rows.append({"id": fid, "fault": name, "where": where,
                     "caught_by": caught, "n": len(caught),
                     "pipeline_stopped": bool(stopped),
                     "penalty": o.get("_penalty"),
                     "detail": {k: str(o[k]) for k in caught}})
    sole = {}
    for r in rows:
        if r["n"] == 1:
            sole[r["caught_by"][0]] = sole.get(r["caught_by"][0], 0) + 1
    before = [k for k in CONTROLS if k not in
              ("RSU tie", "Estimated tax", "Prior-year roll-forward")]
    missed_before = [r["id"] for r in rows
                     if not any(k in before for k in r["caught_by"])]
    out = {"baseline": {k: str(v) for k, v in base.items()}, "rows": rows,
           "sole_catcher": sole,
           "missed_by_pre63_controls": missed_before,
           "missed_by_all": [r["id"] for r in rows if r["n"] == 0]}
    (HERE / "faults_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    o = run()
    for r in o["rows"]:
        print(f"{r['id']:<4} {r['fault']:<44} {r['n']} "
              f"{', '.join(r['caught_by'])}")
    print("sole:", o["sole_catcher"])
    print("missed before 63:", o["missed_by_pre63_controls"])
    print("missed by all:", o["missed_by_all"])
    print("baseline:", o["baseline"])
