"""Can a small local model draft rules that pass tests written in advance?

Seven rules, each with test cases written from the published amounts
before any draft existed. Three rules are drafted twice: from the statute
paragraph alone, and from a packet that adds the provision or revenue
procedure that changes the amount. Every draft goes through
levy.rules.authoring.check; none is accepted without a reviewer.

    python -m chapters.ch18_rules_as_code.draft_rules
"""
import hashlib
import json
import urllib.request
from pathlib import Path

from levy.core.money import D
from levy.rules.authoring import RuleTask, check, prompt

HERE = Path(__file__).parent
CACHE = HERE / "draft_rules_cache.json"
OUT = HERE / "draft_rules_results.json"
MODEL = "qwen3-1.7b:latest"
LAW = json.loads((HERE / "statute_text.json").read_text())
SYSTEM = ("You translate tax law into a small JSON expression language. "
          "Use only the inputs listed. Use the amounts in the law given.")

RP_DEP = ("Rev. Proc. 2025-32, section 4.14(2): For taxable years beginning in "
          "2026, the standard deduction amount under section 63(c)(5) for an "
          "individual who may be claimed as a dependent by another taxpayer "
          "cannot exceed the greater of (1) $1,350, or (2) the sum of $450 and "
          "the individual's earned income.")
RP_AGED = ("Rev. Proc. 2025-32, section 4.14(3): For taxable years beginning in "
           "2026, the additional standard deduction amount under section 63(f) "
           "for the aged or the blind is $1,650. The additional standard "
           "deduction amount is increased to $2,050 if the individual is also "
           "unmarried and not a surviving spouse.")
ST = ("single", "mfj", "mfs", "hoh")

CTC = dict(name="credit_after_phaseout", output_type="dollar",
           inputs={"credit": ("dollar", "child tax credit before the phase-out"),
                   "magi": ("dollar", "modified adjusted gross income"),
                   "status": ("enum", "filing status: single, mfj, mfs or hoh")},
           choices={"status": ST},
           tests=[({"credit": 4400, "magi": 410500, "status": "mfj"}, 3850),
                  ({"credit": 2200, "magi": 200000, "status": "single"}, 2200),
                  ({"credit": 2200, "magi": 201001, "status": "single"}, 2100),
                  ({"credit": 4400, "magi": 300000, "status": "mfj"}, 4400),
                  ({"credit": 1000, "magi": 250000, "status": "hoh"}, 0)],
           source="IRC 24(b)(1), 24(b)(2), 24(h)(3)")
DEP = dict(name="dependent_standard_deduction", output_type="dollar",
           inputs={"basic": ("dollar", "basic standard deduction for the "
                             "filing status, e.g. 16100"),
                   "earned": ("dollar", "the individual's earned income")},
           tests=[({"basic": 16100, "earned": 0}, 1350),
                  ({"basic": 16100, "earned": 4000}, 4450),
                  ({"basic": 16100, "earned": 20000}, 16100),
                  ({"basic": 16100, "earned": 900}, 1350),
                  ({"basic": 16100, "earned": 1000}, 1450)],
           source="IRC 63(c)(5); Rev. Proc. 2025-32 s.4.14(2)")
AGED = dict(name="additional_standard_deduction_2026", output_type="dollar",
            inputs={"boxes": ("int", "number of age-65 and blindness boxes "
                              "checked on line 12d"),
                    "unmarried": ("bool", "true if unmarried and not a "
                                  "surviving spouse")},
            tests=[({"boxes": 0, "unmarried": False}, 0),
                   ({"boxes": 1, "unmarried": False}, 1650),
                   ({"boxes": 2, "unmarried": False}, 3300),
                   ({"boxes": 1, "unmarried": True}, 2050),
                   ({"boxes": 2, "unmarried": True}, 4100)],
            source="IRC 63(f); Rev. Proc. 2025-32 s.4.14(3)")

TASKS = [
    ("CTC phase-out", "statute", RuleTask(text=LAW["us/irc/24/b/1"] + "\n" +
                                          LAW["us/irc/24/b/2"], **CTC)),
    ("CTC phase-out", "packet", RuleTask(text=LAW["us/irc/24/b/1"] + "\n" +
                                         LAW["us/irc/24/b/2"] + "\nSection 24(h)(3): " +
                                         LAW["us/irc/24/h/3"], **CTC)),
    ("Dependent standard deduction", "statute",
     RuleTask(text="Section 63(c)(5): " + LAW["us/irc/63/c/5"], **DEP)),
    ("Dependent standard deduction", "packet",
     RuleTask(text="Section 63(c)(5): " + LAW["us/irc/63/c/5"] + "\n" + RP_DEP, **DEP)),
    ("Additional standard deduction", "statute",
     RuleTask(text="Section 63(f)(1): " + LAW["us/irc/63/f/1"] + "\nSection 63(f)(3): "
              + LAW["us/irc/63/f/3"], **AGED)),
    ("Additional standard deduction", "packet",
     RuleTask(text="Section 63(f)(1): " + LAW["us/irc/63/f/1"] + "\nSection 63(f)(3): "
              + LAW["us/irc/63/f/3"] + "\n" + RP_AGED, **AGED)),
    ("SALT limitation, 2026", "statute", RuleTask(
        name="salt_applicable_limitation_2026", output_type="dollar",
        inputs={"magi": ("dollar", "modified adjusted gross income; the "
                         "taxpayer is not married filing separately")},
        text="Section 164(b)(7), tax year 2026:\n" + LAW["us/irc/164/b/7"],
        tests=[({"magi": 300000}, 40400), ({"magi": 505000}, 40400),
               ({"magi": 605000}, 10400), ({"magi": 700000}, 10000),
               ({"magi": 520000}, 35900)],
        source="IRC 164(b)(7)")),
    ("Indiana exemptions", "statute", RuleTask(
        name="indiana_exemptions", output_type="dollar",
        inputs={"spouse": ("bool", "true if filing jointly"),
                "dependents": ("int", "number of dependents claimed"),
                "additional": ("int", "number of dependents who are "
                               "qualifying dependent children")},
        text=("Indiana Schedule 3 (IT-40): an exemption of $1,000 for you; "
              "$1,000 for your spouse if filing jointly; $1,000 for each "
              "dependent; and an additional $1,500 for each qualifying "
              "dependent child."),
        tests=[({"spouse": False, "dependents": 0, "additional": 0}, 1000),
               ({"spouse": True, "dependents": 0, "additional": 0}, 2000),
               ({"spouse": True, "dependents": 3, "additional": 3}, 9500),
               ({"spouse": False, "dependents": 2, "additional": 1}, 4500),
               ({"spouse": True, "dependents": 1, "additional": 0}, 3000)],
        source="Indiana IT-40 Schedule 3")),
    ("UK VAT registration", "statute", RuleTask(
        name="must_register", output_type="bool",
        inputs={"turnover12m": ("dollar", "VAT taxable turnover in the last "
                                "12 months, GBP"),
                "next30": ("dollar", "VAT taxable turnover expected in the "
                           "next 30 days alone, GBP")},
        text=("A business must register for VAT if its VAT taxable turnover "
              "for the last 12 months goes over GBP 90,000, or if it expects "
              "its turnover to go over GBP 90,000 in the next 30 days alone."),
        tests=[({"turnover12m": 89000, "next30": 0}, False),
               ({"turnover12m": 90000, "next30": 0}, False),
               ({"turnover12m": 90001, "next30": 0}, True),
               ({"turnover12m": 10000, "next30": 95000}, True),
               ({"turnover12m": 50000, "next30": 90000}, False)],
        source="VATA 1994 Sch. 1; GBP 90,000 from 1 April 2024")),
    ("India CGST", "statute", RuleTask(
        name="cgst", output_type="dollar",
        inputs={"supplier_state": ("text", "two-digit state code of the supplier"),
                "place_of_supply": ("text", "two-digit state code of the place "
                                    "of supply"),
                "value": ("dollar", "taxable value in INR"),
                "rate": ("rate", "GST rate from the HSN rate master, e.g. 0.18")},
        text=("CGST Act s.9 and IGST Act ss.5, 7-8: a supply where the "
              "supplier and the place of supply are in the same State is an "
              "intra-State supply, taxed with CGST and SGST, each at half the "
              "GST rate. A supply between States is an inter-State supply, "
              "taxed with IGST at the full rate and no CGST."),
        tests=[({"supplier_state": "27", "place_of_supply": "27", "value": 1000,
                 "rate": "0.18"}, 90),
               ({"supplier_state": "27", "place_of_supply": "29", "value": 1000,
                 "rate": "0.18"}, 0),
               ({"supplier_state": "07", "place_of_supply": "07", "value": 250000,
                 "rate": "0.05"}, 6250),
               ({"supplier_state": "29", "place_of_supply": "27", "value": 5000,
                 "rate": "0.40"}, 0),
               ({"supplier_state": "27", "place_of_supply": "27", "value": 100,
                 "rate": "0.18"}, 9)],
        source="CGST Act s.9; IGST Act ss.5, 7-8")),
]


EXAMPLE = """Worked example (a different rule, for the format only):
Law: the penalty is 5 percent of the unpaid tax for each month the return
is late, but not more than 25 percent of the unpaid tax in total.
Inputs: unpaid (dollar), months (int). Output: penalty (dollar).
Answer:
{"op": "min", "args": [
  {"op": "mul", "args": [{"num": "0.25"}, {"input": "unpaid"}]},
  {"op": "mul", "args": [{"op": "mul", "args": [{"num": "0.05"},
     {"input": "months"}]}, {"input": "unpaid"}]}]}
"""


def with_example():
    """Third condition: the fullest text for each rule, plus one worked
    example of the expression language on an unrelated rule."""
    from dataclasses import replace
    best = {}
    for rule, cond, task in TASKS:
        best[rule] = task          # later entries (packets) overwrite statute
    return [(rule, "example", replace(t, text=t.text + "\n\n" + EXAMPLE))
            for rule, t in best.items()]


def ollama(p):
    key = hashlib.sha256(f"{MODEL}|{SYSTEM}|{p}".encode()).hexdigest()
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    if key in cache:
        return cache[key]
    body = json.dumps({"model": MODEL, "prompt": p, "system": SYSTEM,
                       "stream": False, "think": False,
                       "options": {"temperature": 0, "num_predict": 400,
                                   "seed": 7}}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body,
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1200) as r:
        out = json.loads(r.read())["response"]
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    cache[key] = out
    CACHE.write_text(json.dumps(cache, indent=1))
    return out


def run(verbose=True):
    rows = []
    for rule, cond, task in TASKS + with_example():
        text = ollama(prompt(task))
        chk, _ = check(task, text)
        rows.append({"rule": rule, "condition": cond, "parsed": chk.parsed,
                     "inputs_ok": chk.inputs_ok, "passed": chk.passed,
                     "total": chk.total, "ok": chk.ok, "error": chk.error,
                     "draft": text.strip()[:600]})
        if verbose:
            print(f"{rule:32} {cond:8} parsed={chk.parsed!s:5} "
                  f"tests {chk.passed}/{chk.total}  {chk.error[:90]}", flush=True)
    summary = {"model": MODEL, "drafts": len(rows),
               "parsed": sum(r["parsed"] for r in rows),
               "all_tests_passed": sum(r["ok"] for r in rows)}
    for c in ("statute", "packet", "example"):
        rs = [r for r in rows if r["condition"] == c]
        summary[c] = {"drafts": len(rs), "parsed": sum(r["parsed"] for r in rs),
                      "inputs_ok": sum(r["inputs_ok"] for r in rs),
                      "tests_passed": sum(r["passed"] for r in rs),
                      "tests_total": sum(r["total"] for r in rs),
                      "all_passed": sum(r["ok"] for r in rs)}
    OUT.write_text(json.dumps({"summary": summary, "rows": rows}, indent=1))
    if verbose:
        print(summary)
    return summary


if __name__ == "__main__":
    run()
