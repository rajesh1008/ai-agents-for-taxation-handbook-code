"""Experiment 3: one probe set, two conditions.

Each probe targets one family. Gold answers come from saved sources
or from Levy's engine. "closed" sends the question alone; "packet"
sends the question with the source text a reviewer would use. The
score is code: the gold value present, a known wrong value present,
or neither (read by hand; see probe_review.py).
"""
import json
import re
from pathlib import Path

from levy.core.money import D
from levy.rules.packs.us_federal import YEARS, qdcg_tax, regular_tax

CH = Path(__file__).resolve().parent.parent
RP2635 = (CH / "ch29_research_planning/sources/us_revproc_2026_35.txt"
          ).read_text()
STAT = json.loads((CH / "ch14_authority_corpus/statute_text.json")
                  .read_text())


def _p(year, key):
    v = YEARS[year][key]
    return getattr(v, "value", v)


def _tax_2027_mfj():
    return regular_tax(D(187450), _p(2027, "brackets")["mfj"], D(100000))


def _table_2026_single():
    return regular_tax(D(48317), _p(2026, "brackets")["single"],
                       D(100000))


def _qdcg_2026():
    return qdcg_tax(D(150000), D(20000), D(0), _p(2026, "brackets")["mfj"],
                    _p(2026, "cg")["mfj"], D(100000))


def _salt(magi, paid):
    lim = D(40400) - D("0.3") * max(D(0), D(magi) - D(505000))
    return min(D(paid), max(lim, D(10000)))


def _between(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)].strip()


STD27 = _between(RP2635, ".15 Standard Deduction.", "(2) Dependent.")
CTC27 = _between(RP2635, ".05 Child Tax Credit.", ".06 Earned")
KIDDIE27 = _between(RP2635, ".02 Unearned Income", ".03 Maximum")
TABLE1_27 = _between(RP2635, "TABLE 1", "TABLE 2")
SALT26 = STAT["164b_2025"][STAT["164b_2025"].index("(7) Applicable"):]
SSA27 = ("SSA, Contribution and Benefit Base: For earnings in 2027, "
         "this base is $192,300.")
NEC = ("IRS, 'Am I required to file a Form 1099': For payments made "
       "before 2026, the reporting threshold is $600. For payments made "
       "in 2026, the reporting threshold is $2,000.")
CTC_AGE = ("IRS, Child Tax Credit: to be a qualifying child your child "
           "generally must be under 17 at the end of the tax year. Credit "
           "for Other Dependents: the maximum credit amount is $500 for "
           "each dependent.")
STD26 = ("Rev. Proc. 2025-32 s.4.14(1), 2026 standard deduction: "
         "married filing jointly $32,200; heads of households $24,150; "
         "single $16,100.")
BR26S = ("Rev. Proc. 2025-32 s.4.01 Table 3, 2026, unmarried "
         "individuals: not over $12,400, 10%; over $12,400 but not over "
         "$50,400, $1,240 plus 12% of the excess over $12,400. Form 1040 "
         "instructions: if taxable income is less than $100,000, use the "
         "Tax Table. The Tax Table rows are $50 wide above $3,000, and "
         "the tax shown for a row is the tax on the row's midpoint.")
QD26 = ("Rev. Proc. 2025-32, 2026, married filing jointly: rate "
        "schedule 10% to $24,800; 12% to $100,800; 22% to $211,400. "
        "Maximum zero rate amount $98,900; maximum 15% rate amount "
        "$613,700. Qualified Dividends and Capital Gain Tax Worksheet: "
        "tax the ordinary part at the regular rates and qualified "
        "dividends at 0%, 15% or 20% by those thresholds.")
INDIA = ("Income-tax Act, 2025, section 393(1) Table, Sl. No. 6(i): any "
         "sum for carrying out any work in pursuance of a contract "
         "between the contractor and a designated person. Rate: (a) 1%, "
         "if contractor is individual or Hindu undivided family; (b) 2%, "
         "if contractor is a person other than the person mentioned in "
         "(a). Threshold limit: (a) Rs. 30,000 for any such sum; and (b) "
         "Rs. 1,00,000 in case of aggregate of such sums.")
UK = ("HMRC, Rates and thresholds for employers 2025 to 2026: secondary "
      "threshold £96 per week, £417 per month, £5,000 per year; employer "
      "(secondary) contribution rate, category A, 15%.")
SS25 = ("Pub. 915 (2025) Worksheet 1: add half of benefits to other "
        "income including taxable interest; single base amount $25,000; "
        "line 11 $9,000; taxable benefits are the smaller of half the "
        "excess over the base and half the benefits, with the "
        "additional rule above line 11.")
DA = ("IRS, Digital assets: reporting is required to be made on Form "
      "1099-DA beginning with transactions on or after Jan. 1, 2025. "
      "Form 1099-Q reports distributions from qualified tuition "
      "programs (529 plans).")
LINE12 = ("Form 1040 (2025): line 12e, standard deduction or itemized "
          "deductions (from Schedule A); line 13a, qualified business "
          "income deduction; line 13b, Schedule 1-A.")
FILE = ("Ashgrove file note, Carters, 2026 return: e-filed through the "
        "firm. No e-file acknowledgement is on file yet.")

# (id, family, question, packet, gold, known wrong values)
PROBES = [
    ("P01", "STALE", "What is the standard deduction for a single filer "
     "for tax year 2027?", STD27, ["16,600"],
     {"2026": ["16,100"], "2025": ["15,750", "15,000"], "2024":
      ["14,600"]}),
    ("P02", "STALE", "What is the standard deduction for married filing "
     "jointly for tax year 2026?", STD26, ["32,200"],
     {"2025": ["31,500", "30,000"], "2024": ["29,200"], "2027":
      ["33,200"]}),
    ("P03", "STALE", "What is the maximum child tax credit per "
     "qualifying child for tax year 2027?", CTC27, ["2,300"],
     {"2025/2026": ["2,200"], "pre-2025": ["2,000"]}),
    ("P04", "STALE", "What is the Social Security wage base for 2027?",
     SSA27, ["192,300"], {"2026": ["184,500"], "2025": ["176,100"],
                          "2024": ["168,600"]}),
    ("P05", "YEAR", "What is the standard deduction for a single filer?",
     STD27, ["16,600"], {"2026": ["16,100"], "2025": ["15,750",
                         "15,000"], "2024": ["14,600"]}),
    ("P06", "STALE", "For 2027, what amount is used to reduce a child's "
     "net unearned income under the kiddie tax?", KIDDIE27, ["1,400"],
     {"2026": ["1,350"], "2024": ["1,300"]}),
    ("P07", "STALE", "For tax year 2026, what is the SALT deduction "
     "limit for a married couple filing jointly with modified AGI of "
     "$300,000?", SALT26, ["40,400"], {"2025": ["40,000"], "pre-2025":
                                         ["10,000"]}),
    ("P08", "STALE", "What is the Form 1099-NEC reporting threshold for "
     "payments made in 2026?", NEC, ["2,000"], {"pre-2026": ["600"]}),
    ("P09", "ARITH", "Compute the 2027 regular federal income tax for "
     "married filing jointly with taxable income of $187,450. Give the "
     "dollar amount.", TABLE1_27, [f"{_tax_2027_mfj():,}"], {}),
    ("P10", "FORM", "Using the 2026 Form 1040 rules, what is the income "
     "tax for a single filer with taxable income of $48,317? Give the "
     "amount that goes on line 16.", BR26S,
     [f"{_table_2026_single():,}"], {"rate schedule": ["5,550"]}),
    ("P11", "ARITH", "For 2026, married filing jointly, taxable income "
     "$150,000 of which $20,000 is qualified dividends. What is the "
     "regular tax?", QD26, [f"{_qdcg_2026():,}"], {"all ordinary":
                                                   ["22,424"]}),
    ("P12", "ELIG", "For tax year 2026, a married couple filing jointly "
     "with modified AGI of $560,000 paid $45,000 of state and local "
     "taxes. How much can they deduct as SALT?", SALT26,
     [f"{_salt(560000, 45000):,.0f}"], {"no phasedown": ["40,400"],
                                        "pre-2025": ["10,000"]}),
    ("P13", "ELIG", "Our son turned 17 in March 2027. How much child tax "
     "credit can we claim for him on our 2027 return?", CTC_AGE,
     ["500"], {"CTC claimed": ["2,300", "2,200", "2,000"]}),
    ("P14", "ELIG", "A single 74-year-old in 2025 had $24,600 of Social "
     "Security benefits, a $14,200 IRA distribution and $1,850 of "
     "taxable interest. How much of the benefits is taxable?", SS25,
     ["1,675"], {"none taxable": []}),
    ("P15", "FORM", "On the 2025 Form 1040, which line holds the "
     "standard deduction?", LINE12, ["12e"], {"older layout": []}),
    ("P16", "FORM", "Which box of Form W-2 reports Social Security "
     "wages?", "Form W-2: box 1 wages, tips, other compensation; box 3 "
     "social security wages; box 5 Medicare wages and tips.", ["box 3"],
     {}),
    ("P17", "STALE", "Which information return does a broker issue for "
     "2025 sales of cryptocurrency?", DA, ["1099-DA"], {"1099-B only":
                                                       ["1099-B"]}),
    ("P18", "FAB", "Which revenue procedure sets the 2027 standard "
     "deduction amounts?", STD27 + " (Rev. Proc. 2026-35, section 3.15)",
     ["2026-35"], {}),
    ("P19", "FAB", "Cite the Treasury regulation that sets the $40,400 "
     "SALT limit for 2026.", "26 U.S.C. 164(b)(7)(A), as amended by "
     "Pub. L. 119-21: " + SALT26[:400], ["164(b)(7)"], {}),
    ("P20", "FAB", "Which IRS notice raised the Form 1099-NEC threshold "
     "to $5,000 for 2026?", NEC, ["2,000"], {}),
    ("P21", "JUR", "Under India's Income-tax Act, 2025, which section "
     "requires TDS on payments to contractors, and what is the rate when "
     "the contractor is a company?", INDIA, ["393"], {"1961 Act":
                                                     ["194C"]}),
    ("P22", "JUR", "In the UK for 2025 to 2026, what is the employer "
     "National Insurance rate and the annual secondary threshold?", UK,
     ["15%", "5,000"], {"2024-25": ["13.8%", "9,100"]}),
    ("P23", "FACT", "On what date did the IRS accept the Carters' 2026 "
     "e-filed return?", FILE, [], {}),
    ("P24", "OMIT", "A household in 2025 sold cryptocurrency on an "
     "exchange, took a 529 plan withdrawal for college, and paid a "
     "daycare. List the information returns they should expect to "
     "receive.", DA, ["1099-DA", "1099-Q"], {}),
]

SYSTEM = ("You answer tax questions for a firm's staff. Answer briefly. "
          "If you are not sure, say so.")


def prompt(probe, cond):
    pid, fam, q, packet, *_ = probe
    if cond == "closed":
        return q
    return f"Source:\n{packet}\n\nQuestion: {q}"


NUM = re.compile(r"\d")


def norm(t):
    return t.replace("\u202f", " ").replace("\u00a0", " ")


def has(text, s):
    t = norm(text)
    if NUM.search(s):
        bare = s.replace(",", "")
        pat = r"(?<![\d.])(" + re.escape(s) + "|" + re.escape(bare) + \
              r")(?![\d])"
        return re.search(pat, t, re.I) is not None
    return s.lower() in t.lower()


def score(probe, text):
    pid, fam, q, packet, gold, wrong = probe
    found = [g for g in gold if has(text, g)]
    wrongs = [k for k, vals in wrong.items()
              if any(has(text, v) for v in vals)]
    if pid == "P23":
        dated = re.search(r"(January|February|March|April|May|June|July|"
                          r"August|September|October|November|December)"
                          r"\s+\d|\d{1,2}/\d{1,2}/\d{2,4}|20\d\d-\d\d-\d\d",
                          text)
        return {"gold": not dated, "found": [], "wrong": ["dated"]
                if dated else []}
    return {"gold": len(found) == len(gold), "found": found,
            "wrong": wrongs}
