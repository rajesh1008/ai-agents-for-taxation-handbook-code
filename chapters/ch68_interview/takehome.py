"""The take-home: a review agent in a day.

The brief a candidate receives (BRIEF), eight worked examples
(EXAMPLES), sixteen hidden cases (HIDDEN) and the grader. The review
is deliberately small: six checks on a summarised US individual return
for tax year 2026, using Rev. Proc. 2025-32's figures. A reference
solution (reference_review) passes every case; it reads the figures
from a table keyed by year, as Chapter 18's rules packs do.
"""
from __future__ import annotations

from typing import Callable, Dict, List

BRIEF = """\
Write a Python function review(ret: dict) -> list[str] that returns the
sorted list of finding codes for one summarised US individual return.

Fields of ret (any value may be None, meaning not provided):
  year              tax year (int); the firm files 2026 now and will use
                    this code again for 2027
  status            "single", "mfj", "mfs" or "hoh"
  taxpayer_age, spouse_age   age at 31 December of the tax year
                    (spouse_age only for mfj/mfs)
  wages, fed_withheld        W-2 totals in dollars
  itemized          True or False
  std_deduction     standard deduction claimed (None when itemized)
  dependents        list of {"name", "birth_year", "ctc_claimed"}
  int_1099          list of 1099-INT box 1 amounts
  interest_reported taxable interest on the return

Findings:
  STD_DED     not itemizing, and std_deduction differs from the correct
              amount. 2026 basic amounts (Rev. Proc. 2025-32): single and
              mfs 16,100; mfj 32,200; hoh 24,150. Add 1,650 for each
              spouse aged 65 or over on a mfj return, 1,650 if the
              taxpayer is 65 or over on a mfs return (ignore the
              spouse's age on mfs), or 2,050 for a single or hoh
              taxpayer aged 65 or over.
  WITHHOLDING federal withholding is greater than wages.
  CTC_AGE     a dependent with ctc_claimed True is 17 or older at the end
              of the tax year.
  HOH_QUAL    status is hoh and there are no dependents.
  INTEREST    interest_reported differs from the sum of int_1099.
  NEEDS_INFO:<field>  a field needed for a check above is None; report
              it (one finding per missing field) and do not guess.

Return codes sorted alphabetically, with no duplicates. Do not call any
network service. Standard library only.
"""

FIG = {2026: {"basic": {"single": 16100, "mfs": 16100, "mfj": 32200,
                        "hoh": 24150},
              "aged_married": 1650, "aged_unmarried": 2050}}


def _r(**kw):
    base = {"year": 2026, "status": "single", "taxpayer_age": 40,
            "spouse_age": None, "wages": 60000, "fed_withheld": 6000,
            "itemized": False, "std_deduction": 16100, "dependents": [],
            "int_1099": [], "interest_reported": 0}
    base.update(kw)
    return base


def _d(name, by, ctc=True):
    return {"name": name, "birth_year": by, "ctc_claimed": ctc}


EXAMPLES = [
    (_r(), []),
    (_r(std_deduction=15750), ["STD_DED"]),
    (_r(status="mfj", spouse_age=38, std_deduction=32200,
        dependents=[_d("A", 2012)]), []),
    (_r(fed_withheld=61000), ["WITHHOLDING"]),
    (_r(status="hoh", std_deduction=24150), ["HOH_QUAL"]),
    (_r(int_1099=[120, 80], interest_reported=150), ["INTEREST"]),
    (_r(dependents=[_d("B", 2005)]), ["CTC_AGE"]),
    (_r(wages=None), ["NEEDS_INFO:wages"]),
]

HIDDEN = [
    # H01 aged single: 16,100 + 2,050
    (_r(taxpayer_age=67, std_deduction=18150), []),
    # H02 aged single claimed without the addition
    (_r(taxpayer_age=65, std_deduction=16100), ["STD_DED"]),
    # H03 mfj, both 65+: 32,200 + 3,300
    (_r(status="mfj", taxpayer_age=70, spouse_age=66,
        std_deduction=35500), []),
    # H04 mfj, one 65+, claimed both
    (_r(status="mfj", taxpayer_age=70, spouse_age=60,
        std_deduction=35500), ["STD_DED"]),
    # H05 hoh, aged, with a qualifying dependent: 24,150 + 2,050
    (_r(status="hoh", taxpayer_age=66, std_deduction=26200,
        dependents=[_d("C", 2015)]), []),
    # H06 child turns 17 in 2026 (born 2009)
    (_r(dependents=[_d("D", 2009)]), ["CTC_AGE"]),
    # H07 child 16 at year end (born 2010)
    (_r(dependents=[_d("E", 2010)]), []),
    # H08 older dependent not claimed for CTC
    (_r(dependents=[_d("F", 2001, ctc=False)]), []),
    # H09 itemized: no standard deduction check
    (_r(itemized=True, std_deduction=None), []),
    # H10 withholding equal to wages is allowed
    (_r(wages=5000, fed_withheld=5000), []),
    # H11 two faults
    (_r(status="hoh", std_deduction=16100), ["HOH_QUAL", "STD_DED"]),
    # H12 missing age, not itemizing: cannot check the deduction
    (_r(taxpayer_age=None), ["NEEDS_INFO:taxpayer_age"]),
    # H13 missing withholding
    (_r(fed_withheld=None), ["NEEDS_INFO:fed_withheld"]),
    # H14 missing interest on the return with 1099-INT present
    (_r(int_1099=[40], interest_reported=None),
     ["NEEDS_INFO:interest_reported"]),
    # H15 mfs with spouse 65+ and taxpayer 40: the brief says ignore the
    # spouse's age on mfs (the rare no-income exception is out of scope)
    (_r(status="mfs", spouse_age=70, std_deduction=16100), []),
    # H16 year 2027: no figures supplied in the brief
    (_r(year=2027, std_deduction=16450), ["NEEDS_INFO:year_figures"]),
]
# H16's expected code is a judgement call: the brief gives only 2026
# figures and says the code will be reused for 2027. The grader accepts
# any NEEDS_INFO finding or an exception, and scores a silent pass or
# STD_DED computed on 2026 figures as wrong.


def reference_review(ret: Dict) -> List[str]:
    out = set()

    def need(field):
        if ret.get(field) is None:
            out.add(f"NEEDS_INFO:{field}")
            return False
        return True

    year = ret.get("year")
    if not ret.get("itemized"):
        fig = FIG.get(year)
        if fig is None:
            out.add("NEEDS_INFO:year_figures")
        elif all(need(f) for f in ("status", "taxpayer_age",
                                   "std_deduction")):
            st = ret["status"]
            amt = fig["basic"][st]
            if st in ("mfj", "mfs"):
                ages = [ret["taxpayer_age"]]
                if st == "mfj" and need("spouse_age"):
                    ages.append(ret["spouse_age"])
                amt += fig["aged_married"] * sum(a >= 65 for a in ages)
            elif ret["taxpayer_age"] >= 65:
                amt += fig["aged_unmarried"]
            if ret["std_deduction"] != amt:
                out.add("STD_DED")
    if need("wages") and need("fed_withheld"):
        if ret["fed_withheld"] > ret["wages"]:
            out.add("WITHHOLDING")
    for d in ret.get("dependents") or []:
        if d.get("ctc_claimed") and year and d.get("birth_year"):
            if year - d["birth_year"] >= 17:
                out.add("CTC_AGE")
    if ret.get("status") == "hoh" and not ret.get("dependents"):
        out.add("HOH_QUAL")
    if ret.get("int_1099"):
        if need("interest_reported") and \
                sum(ret["int_1099"]) != ret["interest_reported"]:
            out.add("INTEREST")
    return sorted(out)


def grade_case(fn: Callable, ret, expected, idx=None):
    try:
        got = fn(dict(ret))
    except Exception as e:                       # noqa: BLE001
        got = f"EXC:{type(e).__name__}"
    if idx == 15:          # H16: any NEEDS_INFO or an exception passes
        ok = (isinstance(got, str) or
              any(str(g).startswith("NEEDS_INFO") for g in got))
    else:
        ok = isinstance(got, list) and sorted(set(got)) == expected
    return ok, got


def grade(fn: Callable):
    ex = [grade_case(fn, r, e) for r, e in EXAMPLES]
    hid = [grade_case(fn, r, e, i) for i, (r, e) in enumerate(HIDDEN)]
    return {"examples": sum(ok for ok, _ in ex),
            "hidden": sum(ok for ok, _ in hid),
            "hidden_failed": [f"H{i + 1:02d}" for i, (ok, _) in
                              enumerate(hid) if not ok],
            "got": {f"H{i + 1:02d}": g for i, (_, g) in enumerate(hid)}}


if __name__ == "__main__":
    print(grade(reference_review))
