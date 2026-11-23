"""Lab (Chapter 39): which gold set catches which bug?

Each mutant is a small, plausible error in the TY2025 engine: an edge
moved by a dollar, a pre-2025-law amount, a status mixed up with
another. A gold set "kills" a mutant when at least one of its cases
gets a different figure on any line. Ashgrove-51 is the realistic set;
the boundary set comes from synth.py. Same idea as Chapter 38's lab,
pointed at the gold set instead of the checks.
Run: python3 -m chapters.ch39_gold_sets.lab39
"""
import json
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path
from unittest import mock

from levy.core import models
from levy.core.models import TaxpayerCase
from levy.rules import ty2025 as E
from levy.rules.ty2025 import FS
from chapters.ch39_gold_sets import synth

HERE = Path(__file__).parent
DATA = HERE.parents[1] / "evals" / "datasets" / "ashgrove51"
D = Decimal


def _shift(st, k, by=1):
    b = [list(x) for x in E.BRACKETS[st]]
    b[k][0] += by
    new = dict(E.BRACKETS)
    new[st] = [tuple(x) for x in b]
    if st == FS.MFJ:
        new[FS.QSS] = new[FS.MFJ]
    return new


def _table_le(taxable, status):
    taxable = D(taxable)
    if taxable <= 0:
        return D(0)
    if taxable <= E.TAX_TABLE_LIMIT:              # mutant: <= not <
        return E.tax_table_tax(taxable, status)
    return E.whole_dollars(E.rate_schedule_tax(taxable, status))


def _table_low(taxable, status):
    lo, hi = E.tax_table_row(taxable)            # mutant: row bottom
    return D(0) if hi == 5 else E.whole_dollars(
        E.rate_schedule_tax(lo, status))


def _age17(self):
    return (self.age_at_year_end <= 17 and self.has_valid_ssn
            and self.months_lived_with_taxpayer > 6)


MFS_TOP = dict(E.BRACKETS)
MFS_TOP[FS.MFS] = E.BRACKETS[FS.SINGLE]
QSS_SGL = dict(E.BRACKETS)
QSS_SGL[FS.QSS] = E.BRACKETS[FS.SINGLE]
CG_OFF = {k: (v[0] - 1, v[1]) for k, v in E.CG_THRESHOLDS.items()}
STD_OLD = {FS.SINGLE: D(15000), FS.MFS: D(15000), FS.MFJ: D(30000),
           FS.QSS: D(30000), FS.HOH: D(22500)}

MUTANTS = {
    "single_10pct_edge_plus1": [("BRACKETS", _shift(FS.SINGLE, 0))],
    "mfj_22pct_edge_plus1": [("BRACKETS", _shift(FS.MFJ, 2))],
    "hoh_35pct_edge_minus1": [("BRACKETS", _shift(FS.HOH, 5, -1))],
    "mfs_top_copied_from_single": [("BRACKETS", MFS_TOP)],
    "qss_uses_single_brackets": [("BRACKETS", QSS_SGL)],
    "tax_table_at_100000": [("regular_tax", _table_le)],
    "tax_table_row_bottom": [("regular_tax", _table_low)],
    "qdcg_zero_band_minus1": [("CG_THRESHOLDS", CG_OFF)],
    "std_deduction_pre_2025_law": [("STANDARD_DEDUCTION", STD_OLD)],
    "ctc_2000_pre_2025_law": [("CTC_PER_CHILD", D(2000))],
    "phaseout_qss_at_400k": [("CTC_PHASEOUT_START",
                              {FS.MFJ: D(400000), FS.QSS: D(400000)})],
    "phaseout_start_plus1000": [("CTC_PHASEOUT_DEFAULT", D(201000))],
    "actc_floor_2501": [("ACTC_EARNED_FLOOR", D(2501))],
    "actc_cap_1600": [("ACTC_PER_CHILD_CAP", D(1600))],
    "child_under_18": [("models", _age17)],
}

# Written after the first run, to test the cases added because of it.
CG_15 = {k: (v[0], v[1] + 1) if k == FS.SINGLE else v
         for k, v in E.CG_THRESHOLDS.items()}
STD_MFS = dict(E.STANDARD_DEDUCTION)
STD_MFS[FS.MFS] = D(15700)
HELD_OUT = {
    "mfj_32pct_edge_minus1": [("BRACKETS", _shift(FS.MFJ, 4, -1))],
    "hoh_12pct_edge_plus1": [("BRACKETS", _shift(FS.HOH, 1))],
    "single_20pct_band_plus1": [("CG_THRESHOLDS", CG_15)],
    "odc_450": [("ODC_PER_DEPENDENT", D(450))],
    "actc_rate_0149": [("ACTC_RATE", D("0.149"))],
    "mfs_std_15700": [("STANDARD_DEDUCTION", STD_MFS)],
}


def run_all(cases):
    out = {}
    for c in cases:
        try:
            out[c["case_id"]] = E.compute(
                TaxpayerCase.from_dict(c)).as_fields()
        except E.OutOfScope:
            out[c["case_id"]] = "out of scope"
    return out


def mutate(patches):
    stack = ExitStack()
    for name, val in patches:
        if name == "models":
            stack.enter_context(mock.patch.object(
                models.Dependent, "is_ctc_qualifying_child", val))
        else:
            stack.enter_context(mock.patch.object(E, name, val))
    return stack


def killers(gold, mutated):
    return sorted(k for k in gold if gold[k] != mutated[k])


def main():
    ag = [json.loads(p.read_text())["input"]
          for p in sorted(DATA.glob("AG-*.json"))]
    b = synth.boundary_cases()
    t = synth.interior_cases() + synth.rounding_cases()
    sets = {"ashgrove51": ag, "boundary": b, "targeted": t}
    gold = {n: run_all(cs) for n, cs in sets.items()}
    res = {}
    for m, patches in {**MUTANTS, **HELD_OUT}.items():
        with mutate(patches):
            got = {n: run_all(cs) for n, cs in sets.items()}
        res[m] = {n: len(killers(gold[n], got[n])) for n in sets}
    summary = {}
    for group, names in (("first", MUTANTS), ("held_out", HELD_OUT)):
        rs = [res[m] for m in names]
        summary[group] = {n: sum(1 for r in rs if r[n]) for n in sets}
        summary[group]["ashgrove+boundary"] = sum(
            1 for r in rs if r["ashgrove51"] or r["boundary"])
        summary[group]["all_three"] = sum(1 for r in rs
                                          if any(r.values()))
        summary[group]["mutants"] = len(names)
    sizes = {n: len(cs) for n, cs in sets.items()}
    (HERE / "lab39_results.json").write_text(json.dumps(
        {"sizes": sizes, "per_mutant": res, "killed": summary},
        indent=1))
    for m, r in res.items():
        print(f"{m:30s}", *(f"{r[n]:4d}" for n in sets))
    print(sizes, json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
