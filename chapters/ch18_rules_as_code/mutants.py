"""Mutation testing: plant known bugs in the 2025 pack and see which tests catch them.

A test suite is measured by the bugs it kills. Each mutant changes one thing a
person could plausibly get wrong; each suite is run against it.
Run from code/:  python -m chapters.ch18_rules_as_code.mutants
"""
import copy
import json
import random
from pathlib import Path

from levy.core.money import D, ZERO
from levy.rules.factgraph import Dep, Graph, RuleError
from levy.rules.pack import Param, RulePack
from levy.rules.packs import get_pack
from levy.rules.packs import us_federal as U
from levy.rules.testing import forall, household, value
from chapters.ch18_rules_as_code.golden_ashgrove import DATA, FIELDS, values

OUT = Path(__file__).with_name("mutants_output.json")
BASE = get_pack("us", 2025)


def variant(**param_changes):
    params = dict(BASE.params)
    for k, fn in param_changes.items():
        params[k] = Param(fn(copy.deepcopy(params[k].value)), params[k].source)
    return RulePack("us", 2025, "mutant", BASE.applies_from, BASE.applies_to,
                    params, BASE.builder)


def set_bracket(status, i, upper):
    def f(b):
        rate = b[status][i][1]
        b[status][i] = (D(upper), rate)
        return b
    return f


def set_rate(status, i, rate):
    def f(b):
        b[status][i] = (b[status][i][0], D(rate))
        return b
    return f


def build(pack, patch=None):
    d = pack.build()
    if patch:
        patch(d)
    return d


def no_round_line1a(d):
    d.facts["/line1a"].expr = Dep("/w2Box1Total")


def qss_as_single(d):
    from levy.rules.factgraph import Call
    f = d.facts["/line16"]
    old = f.expr.fn
    f.expr.fn = lambda ti, st, qd, g: old(ti, "single" if st == "qss" else st, qd, g)


def drop_63c6(d):
    sd = d.facts["/standardDeduction"]
    sd.expr = sd.expr.base


def std_mfj(v):
    v["mfj"] = D(31000)
    return v


MUTANTS = {
    "bracket bound typo (MFJ 96,950 -> 96,590)":
        (variant(brackets=set_bracket("mfj", 1, 96590)), None),
    "rate typo (HOH 22% -> 21%)":
        (variant(brackets=set_rate("hoh", 2, "0.21")), None),
    "Tax Table rule missing (always worksheet)":
        (variant(table_limit=lambda v: D(0)), None),
    "wages not rounded before adding":
        (BASE, no_round_line1a),
    "QSS taxed on single brackets":
        (BASE, qss_as_single),
    "MFJ standard deduction 31,000":
        (variant(std=std_mfj), None),
    "0% capital gain ceiling typo (single 48,350 -> 43,850)":
        (variant(cg=lambda v: {**v, "single": (D(43850), v["single"][1])}), None),
    "aged/blind amount 1,600 -> 1,500":
        (variant(aged_blind=lambda v: D(1500)), None),
    "dependent floor 1,350 -> 1,300":
        (variant(dep_floor=lambda v: D(1300)), None),
    "63(c)(6) zero standard deduction missing":
        (BASE, drop_63c6),
}


# --- suites -------------------------------------------------------------
def suite_golden(d):
    import json as _j
    for f in sorted(DATA.glob("AG-*.json")):
        rec = _j.loads(f.read_text())
        g = Graph(d, values(rec["input"]))
        for k, p in FIELDS.items():
            if k in ("taxable_interest", "ordinary_dividends"):
                continue
            if int(g.get(p).value) != rec["gold"][k]:
                return True
    return False


CARTERS = {"/filingStatus": "mfj", "/w2Box1Total": D("301510"), "/otherWages": 0,
           "/taxableInterest": D("1240"), "/qualifiedDividends": D("2410"),
           "/ordinaryDividends": D("2860"), "/retirementIncome": 0,
           "/capitalGain": D("7109"), "/qdcgNetGain": D("4890"),
           "/schedule1Income": 0, "/adjustments": 0,
           "/canBeClaimedAsDependent": False, "/dualStatusAlien": False,
           "/agedBlindBoxes": 0, "/electsToItemize": False, "/qbiDeduction": 0,
           "/schedule1A": 0}


def suite_carters(d):
    return Graph(d, CARTERS).get("/line16").value != 52530


def suite_properties(d):
    props = []

    def mono(c):
        lo = value(d, c, "/line16")
        hi = value(d, dict(c, **{"/w2Box1Total": c["/w2Box1Total"] + 100}), "/line16")
        return None if hi >= lo else "decrease"

    def bound(c):
        ti, tax = value(d, c, "/line15"), value(d, c, "/line16")
        return None if 0 <= tax <= ti * D("0.37") + 1 else "bound"

    def qss(c):
        a = value(d, dict(c, **{"/filingStatus": "qss"}), "/line16")
        b = value(d, dict(c, **{"/filingStatus": "mfj"}), "/line16")
        return None if a == b else "qss"
    return any(forall(household, p, n=150) is not None for p in (mono, bound, qss))


def suite_unit(d):
    """The targeted unit tests from tests/test_rules.py, rerun on the mutant."""
    c = dict(CARTERS)
    checks = [
        (dict(c, **{"/filingStatus": "mfs", "/spouseItemizesSeparately": True,
                    "/canBeClaimedAsDependent": True, "/earnedIncome": D(5000)}),
         "/standardDeduction", 0),
        (dict(c, **{"/filingStatus": "single", "/canBeClaimedAsDependent": True,
                    "/earnedIncome": D(4000)}), "/standardDeduction", 4450),
        (dict(c, **{"/filingStatus": "single", "/canBeClaimedAsDependent": True,
                    "/earnedIncome": D(500)}), "/standardDeduction", 1350),
    ]
    for case, path, want in checks:
        if Graph(d, case).get(path).value != want:
            return True
    return False


GAP_BASE = {"/otherWages": 0, "/taxableInterest": 0, "/ordinaryDividends": 0,
            "/qualifiedDividends": 0, "/retirementIncome": 0, "/capitalGain": 0,
            "/qdcgNetGain": 0, "/schedule1Income": 0, "/adjustments": 0,
            "/dualStatusAlien": False, "/electsToItemize": False,
            "/qbiDeduction": 0, "/schedule1A": 0,
            "/spouseItemizesSeparately": False}
GAPS = [  # (facts, line, expected), computed by hand from the 2025 form
    (dict(GAP_BASE, **{"/filingStatus": "single", "/w2Box1Total": D(40000),
                       "/canBeClaimedAsDependent": False, "/agedBlindBoxes": 1}),
     "/line12e", 17750),
    (dict(GAP_BASE, **{"/filingStatus": "single", "/w2Box1Total": D(6200),
                       "/canBeClaimedAsDependent": True, "/earnedIncome": D(6200),
                       "/agedBlindBoxes": 0}), "/line12e", 6650),
    (dict(GAP_BASE, **{"/filingStatus": "mfs", "/w2Box1Total": D(52000),
                       "/canBeClaimedAsDependent": False, "/agedBlindBoxes": 0,
                       "/spouseItemizesSeparately": True}), "/line12e", 0),
    # second round, each written to kill a surviving mutant
    (dict(GAP_BASE, **{"/filingStatus": "mfj", "/w2Box1Total": D(60000),
                       "/canBeClaimedAsDependent": False, "/agedBlindBoxes": 2}),
     "/line12e", 34700),
    (dict(GAP_BASE, **{"/filingStatus": "single", "/w2Box1Total": D(400),
                       "/taxableInterest": D(1500), "/earnedIncome": D(400),
                       "/canBeClaimedAsDependent": True, "/agedBlindBoxes": 0}),
     "/line12e", 1350),
    (dict(GAP_BASE, **{"/filingStatus": "single", "/w2Box1Total": D(58000),
                       "/ordinaryDividends": D(4000), "/qualifiedDividends": D(4000),
                       "/canBeClaimedAsDependent": False, "/agedBlindBoxes": 0}),
     "/line16", 4835),
]
ROUND1 = GAPS[:3]


def suite_gaps1(d):
    return any(Graph(d, f).get(p).value != want for f, p, want in ROUND1)


def suite_gaps(d):
    return any(Graph(d, f).get(p).value != want for f, p, want in GAPS)


def suite_param_review(pack):
    """A reviewer ticks every parameter against its cited source: modelled
    here as comparing parameters with the published values."""
    return any(pack.params[k].value != BASE.params[k].value for k in BASE.params)


SUITES = [("Ashgrove-51 golden", suite_golden), ("Carters return", suite_carters),
          ("properties", suite_properties), ("unit tests", suite_unit),
          ("gap households 1", suite_gaps1), ("gap households 2", suite_gaps)]


def run(verbose=True):
    rows = []
    for name, (pack, patch) in MUTANTS.items():
        d = build(pack, patch)
        row = {"mutant": name}
        for sname, fn in SUITES:
            try:
                row[sname] = bool(fn(d))
            except (RuleError, AssertionError) as e:
                row[sname] = True
        row["parameter review"] = suite_param_review(pack)
        rows.append(row)
    names = [s for s, _ in SUITES] + ["parameter review"]
    kills = {s: sum(r[s] for r in rows) for s in names}
    anyk = sum(any(r[s] for s in names[:-1]) for r in rows)
    out = {"mutants": len(rows), "killed_by_suite": kills,
           "killed_by_any_test": anyk, "rows": rows}
    OUT.write_text(json.dumps(out, indent=1))
    if verbose:
        for r in rows:
            print(f"{r['mutant'][:55]:55} " + " ".join(
                "X" if r[s] else "." for s in names))
        print("kills:", kills, "any test:", anyk, "of", len(rows))
    return out


if __name__ == "__main__":
    run()
