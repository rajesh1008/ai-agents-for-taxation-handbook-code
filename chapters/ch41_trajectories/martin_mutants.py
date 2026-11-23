"""Martin's ten mutants (Chapter 41): a held-out test of Chapter 39's
gold sets, written from the mistakes he sees in amended returns, not
from the generator that built the sets.

Each is a plausible slip in the TY2025 engine. A set kills a mutant
when any of its cases changes on any line. The machinery is Lab 39's.
Run: python3 -m chapters.ch41_trajectories.martin_mutants
"""
import json
from decimal import Decimal
from pathlib import Path

from levy.rules import ty2025 as E
from levy.rules.ty2025 import FS
from chapters.ch39_gold_sets import synth
from chapters.ch39_gold_sets.lab39 import DATA, killers, mutate, run_all

HERE = Path(__file__).parent
D = Decimal


def _std(**kw):
    s = dict(E.STANDARD_DEDUCTION)
    s.update(kw)
    return s


def _months6(self):
    return (self.age_at_year_end < 17 and self.has_valid_ssn
            and self.months_lived_with_taxpayer >= 6)


def _under16(self):
    return (self.age_at_year_end < 16 and self.has_valid_ssn
            and self.months_lived_with_taxpayer > 6)


CG_MFJ = dict(E.CG_THRESHOLDS)
CG_MFJ[FS.MFJ] = (E.CG_THRESHOLDS[FS.MFJ][0],
                  E.CG_THRESHOLDS[FS.SINGLE][1])

MARTIN = {
    "hoh_std_as_single": [("STANDARD_DEDUCTION",
                           _std(**{FS.HOH: D(15750)}))],
    "qss_std_as_single": [("STANDARD_DEDUCTION",
                           _std(**{FS.QSS: D(15750)}))],
    "six_months_is_half": [("models", _months6)],
    "child_under_16": [("models", _under16)],
    "odc_forgotten": [("ODC_PER_DEPENDENT", D(0))],
    "mfj_phaseout_at_200k": [("CTC_PHASEOUT_START", {})],
    "actc_floor_3000": [("ACTC_EARNED_FLOOR", D(3000))],
    "actc_rate_10pct": [("ACTC_RATE", D("0.10"))],
    "tax_table_below_50000": [("TAX_TABLE_LIMIT", D(50000))],
    "mfj_20pct_band_from_single": [("CG_THRESHOLDS", CG_MFJ)],
}


def probe() -> dict:
    """Is six_months_is_half a real bug? Take the first Ashgrove-51
    case with a child, set the child's months to 6, and compare."""
    import copy
    for p in sorted(DATA.glob("AG-*.json")):
        c = json.loads(p.read_text())["input"]
        if c["dependents"]:
            break
    c = copy.deepcopy(c)
    c["dependents"][0]["months_lived_with_taxpayer"] = 6
    good = run_all([c])[c["case_id"]]
    with mutate(MARTIN["six_months_is_half"]):
        bad = run_all([c])[c["case_id"]]
    diff = {k: (good[k], bad[k]) for k in good if good[k] != bad[k]}
    return {"case": c["case_id"], "changed": diff}


def main():
    ag = [json.loads(p.read_text())["input"]
          for p in sorted(DATA.glob("AG-*.json"))]
    sets = {"ashgrove51": ag, "boundary": synth.boundary_cases(),
            "targeted": synth.interior_cases() + synth.rounding_cases()}
    gold = {n: run_all(cs) for n, cs in sets.items()}
    res = {}
    for m, patches in MARTIN.items():
        with mutate(patches):
            got = {n: run_all(cs) for n, cs in sets.items()}
        res[m] = {n: len(killers(gold[n], got[n])) for n in sets}
    killed = {n: sum(1 for r in res.values() if r[n]) for n in sets}
    killed["all_three"] = sum(1 for r in res.values() if any(r.values()))
    killed["mutants"] = len(res)
    survivors = [m for m, r in res.items() if not any(r.values())]
    months = {n: sorted({d.get("months_lived_with_taxpayer", 12)
                         for c in cs for d in c["dependents"]})
              for n, cs in sets.items()}
    out = {"per_mutant": res, "killed": killed, "survivors": survivors,
           "months_values_in_sets": months,
           "six_months_probe": probe()}
    (HERE / "martin_results.json").write_text(json.dumps(out, indent=1))
    for m, r in res.items():
        print(f"{m:28s}", *(f"{r[n]:4d}" for n in sets))
    print(json.dumps(killed), survivors)


if __name__ == "__main__":
    main()
