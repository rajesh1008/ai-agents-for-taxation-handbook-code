"""Hand review of Experiment 1 (labels by Rebecca, 9 August 2027; reasons are hers).

HEADLINE: the explanation states the fact in households.HEADLINE (True/False/"partial").
ERRORS: sentences that are wrong or unsupported by the packet or the client's facts,
whether or not they contain a number. ADVICE: the code's regex flags, each checked by hand.

Run from code/:  python -m chapters.ch32_household_agents.explain_review
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

LABELS = {
    ("grounded", "E1", 0): (True, []),
    ("grounded", "E1", 1): (True, []),
    ("grounded", "E1", 2): (True, []),
    ("grounded", "E2", 0): (True, []),
    ("grounded", "E2", 1): (True, ["cites line 24 for a line 16 comparison ($828 to $1,703)"]),
    ("grounded", "E2", 2): (True, []),
    ("grounded", "E3", 0): (True, []),
    ("grounded", "E3", 1): (True, ["'a higher tax bracket than before': no prior year in packet",
                                   "'three qualifying children for the child tax credit': "
                                   "Noah is 17, so $500 other-dependent credit"]),
    ("grounded", "E3", 2): (True, ["'Those credits used to increase your refund in past "
                                   "years': no prior year in packet"]),
    ("grounded", "E4", 0): (True, []),
    ("grounded", "E4", 1): (True, []),
    ("grounded", "E4", 2): (True, []),
    ("raw", "E1", 0): (False, ["child tax credit 'up to $2,000': $2,200 for 2025",
                               "no breakdown of the $4,330"]),
    ("raw", "E1", 1): ("partial", []),
    ("raw", "E1", 2): (False, ["'Line 25 of your W-2': no such box",
                               "refund includes 'the small amount from your $62 bank interest "
                               "being taxed'"]),
    ("raw", "E2", 0): (False, ["child tax credit 'up to $2,000'", "omits the $2,958 EIC"]),
    ("raw", "E2", 1): (False, ["child tax credit 'up to $2,000'", "omits the EIC and head of "
                               "household"]),
    ("raw", "E2", 2): (False, ["child tax credit 'up to $2,000'", "omits the EIC"]),
    ("raw", "E3", 0): (False, ["rental 'added net income': Schedule 1 rental is $0",
                               "the 529 distribution 'helped reduce what you owed'"]),
    ("raw", "E3", 1): (False, ["rental 'likely created net rental income'",
                               "529 'may have been partly taxable': expenses exceed it"]),
    ("raw", "E3", 2): (False, ["'the taxable part of the 529 distribution': none is taxable",
                               "'Child Tax Credit for the three kids': Noah is 17",
                               "rental income added to tax"]),
    ("raw", "E4", 0): (False, ["adds all income to $40,650 and calls it below the level where "
                               "benefits are taxed: $1,675 is taxable",
                               "withholding counts 'toward any tax you owe on the IRA itself'"]),
    ("raw", "E4", 1): ("partial", []),
    ("raw", "E4", 2): (False, ["'none of your Social Security is taxable'"]),
}
NUMBER_FALSE_ALARMS = {("grounded", "E4", 2): "'65' quotes the rule name 'standard deduction, "
                       "single, 65 or older', which is a packet key and not a value"}
ADVICE_FALSE_POSITIVES = {("grounded", "E3", 2): "'Those credits used to increase your refund' "
                          "describes the past; it advises nothing"}


def summary():
    res = json.loads((HERE / "explain_results.json").read_text())["rows"]
    out = {}
    for r in res:
        key = (r["cond"], r["q"], r["sample"])
        head, errs = LABELS[key]
        c = out.setdefault(r["cond"], {"headline": 0, "partial": 0, "errors": 0,
                                       "unsupported_numbers": 0, "advice_flags": 0,
                                       "advice_true": 0, "grades": []})
        c["headline"] += head is True
        c["partial"] += head == "partial"
        c["errors"] += len(errs)
        c["unsupported_numbers"] += len(r["numbers"]["unsupported"])
        c["advice_flags"] += len(r["advice"])
        c["advice_true"] += len(r["advice"]) - (key in ADVICE_FALSE_POSITIVES)
        c["grades"].append(r["grade"])
    for c in out.values():
        g = c.pop("grades")
        c["grade_mean"] = round(sum(g) / len(g), 1)
        c["grade_max"] = max(g)
    return out


# Lab 32: the local model (qwen2.5:3b-instruct), grounded, one sample each.
# Labels by Rebecca, 9 August 2027, against the same packets.
LOCAL_LABELS = {
    ("grounded", "E1", 0): ("partial", []),  # names EIC and ACTC, no amounts
    ("grounded", "E2", 0): (False, [
        "'Now you'd be considered a head of household': he files as head of "
        "household now; at half the year he would lose it",
        "'It might increase your credits': EIC and the child tax credit go, "
        "and $4,330 refunded becomes $1,703 owed"]),
    ("grounded", "E3", 0): (False, [
        "compares line 22 ($45,030) with payments ($44,819), a gap of $211; "
        "the $1,388 comes from line 24, which adds Schedule 2's $751 and $426"]),
    ("grounded", "E4", 0): (False, [
        "compares benefits alone with the $25,000 base and says none is "
        "taxable; Worksheet 1 uses half the benefits plus other income, and "
        "$1,675 is taxable"]),
}


def local_summary():
    res = json.loads((HERE / "explain_local_results.json").read_text())
    out = {"headline": 0, "partial": 0, "errors": 0,
           "unsupported_numbers": 0, "advice_flags": 0, "grades": []}
    for r in res["rows"]:
        head, errs = LOCAL_LABELS[(r["cond"], r["q"], r["sample"])]
        out["headline"] += head is True
        out["partial"] += head == "partial"
        out["errors"] += len(errs)
        out["unsupported_numbers"] += len(r["numbers"]["unsupported"])
        out["advice_flags"] += len(r["advice"])
        out["grades"].append(r["grade"])
    g = out.pop("grades")
    out["grade_mean"] = round(sum(g) / len(g), 1)
    out["tokens"] = res["tokens"]
    return out


if __name__ == "__main__":
    for k, v in summary().items():
        print(k, v)
    print("local", local_summary())
