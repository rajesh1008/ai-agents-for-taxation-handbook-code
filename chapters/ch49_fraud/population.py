"""A synthetic filing season for Experiment 1 (Chapter 49).

season(seed) returns about 2,000 honest returns and 120 fraudulent
ones, 15 for each of eight patterns, as dicts with the fields a
preparing firm holds: this year's figures, last year's contact and
bank details, the bank account for the refund, the dependents' ids
and the day of the season the return was ready.

Honest returns include the awkward cases that make fraud rules
misfire: clients who moved and changed banks, high withholding by
choice, Schedule C businesses with few expenses, separated parents
who both list a child, round-number cash businesses, and 1099-K
totals above receipts (card payments that include sales tax, tips
passed on or refunds).

The tax arithmetic is simplified (TY2025 brackets and standard
deduction from levy.rules.ty2025, EITC from levy.individual.eitc,
self-employment tax at 15.3% of 92.35% of net, a flat child tax
credit). Refunds are illustrative; the experiment is about which
patterns the detectors see.
"""
import random
from decimal import Decimal

from levy.core.models import FilingStatus as FS
from levy.individual import eitc
from levy.rules.ty2025 import regular_tax, STANDARD_DEDUCTION

PATTERNS = ["identity_theft", "overstated_withholding",
            "plateau_sch_c", "unavailable_credit", "fake_2439",
            "duplicate_dependent", "account_mill", "hidden_1099k"]
FSMAP = {"single": FS.SINGLE, "mfj": FS.MFJ, "hoh": FS.HOH}


def _tax(r):
    st = r["filing_status"]
    se = 0.153 * 0.9235 * max(r["sch_c_net"], 0)
    agi = r["wages"] + r["sch_c_net"] + r["other_income"] - se / 2
    ti = max(0.0, agi - float(STANDARD_DEDUCTION[FSMAP[st]]))
    tax = float(regular_tax(Decimal(str(round(ti))), FSMAP[st]))
    n = len(r["child_ids"])
    ctc = min(tax, 2200.0 * n)
    ei = r["wages"] + max(r["sch_c_net"], 0)
    actc = min(1700.0 * n, 2200.0 * n - ctc,
               max(0.0, ei - 2500) * 0.15)
    kids = tuple(eitc.Child(f"c{i}", 8) for i in range(n))
    claim = eitc.Claim(st, Decimal(str(round(ei))),
                       Decimal(str(round(agi))), Decimal(0), 35,
                       35 if st == "mfj" else None, children=kids)
    e, _ = eitc.amount(claim)
    r["eitc"] = float(e)
    pay = (r["withholding"] + r["other_withholding"] + float(e) + actc
           + r["form2439"] + r["unavailable_credit"])
    r["refund"] = round(pay - (tax - ctc) - se, 2)
    return r


def _person(rng, i):
    return {"household": f"H{i:05d}",
            "address": f"{rng.randint(100, 9999)} Elm St #{i}",
            "email": f"client{i}@mail.example",
            "phone": f"260-555-{i % 10000:04d}"}


def honest(rng, i):
    p = _person(rng, i)
    st = rng.choices(["single", "mfj", "hoh"], [45, 35, 20])[0]
    n = 0 if st == "single" and rng.random() < .8 else \
        rng.choices([0, 1, 2, 3], [30, 30, 30, 10])[0]
    if st == "hoh":
        n = max(1, n)
    wages = round(rng.lognormvariate(10.75, 0.55), 2)
    has_c = rng.random() < 0.15
    gross = round(rng.lognormvariate(9.9, 0.7), 2) if has_c else 0.0
    exp_ratio = rng.uniform(0.02, 0.6) if has_c else 0.0
    exp = round(gross * exp_ratio, 2)
    net = round(gross - exp, 2)
    if has_c and rng.random() < 0.10:          # cash business
        net = float(round(net, -2))
        gross = round(net + exp, 2)
    wh_rate = rng.uniform(0.04, 0.14)
    if rng.random() < 0.02:                    # extra withholding
        wh_rate = rng.uniform(0.25, 0.45)
    bank = f"ACCT{i:06d}"
    r = {"id": f"R{i:05d}", **p, "filing_status": st,
         "wages": wages, "withholding": round(wages * wh_rate, 2),
         "other_withholding": 0.0, "other_income": 0.0,
         "sch_c_gross": gross, "sch_c_expenses": exp,
         "sch_c_net": net,
         "form1099k": round(gross * (rng.uniform(1.0, 1.3)
                                     if rng.random() < 0.1 else
                                     rng.uniform(0.3, 1.0)), 2)
         if has_c and rng.random() < 0.5 else 0.0,
         "form2439": 0.0, "form2439_payer": "",
         "unavailable_credit": 0.0,
         "child_ids": [f"K{i:05d}{j}" for j in range(n)],
         "bank_account": bank,
         "filed_day": int(rng.triangular(1, 80, 40)),
         "pattern": None}
    if rng.random() < 0.01:                    # genuine fund credit
        r["form2439"] = round(rng.uniform(50, 900), 2)
        r["form2439_payer"] = rng.choice(["41-6011702", "23-7215730"])
    moved = rng.random() < 0.04
    newclient = rng.random() < 0.08
    r["prior"] = None if newclient else {
        "bank_account": bank if not moved or rng.random() < .5
        else f"OLD{i:06d}",
        "address": p["address"] if not moved else "old address",
        "email": p["email"] if rng.random() < 0.95 else "old@x",
        "phone": p["phone"] if rng.random() < 0.95 else "old"}
    return _tax(r)


def fraud(rng, i, kind, honest_returns, k):
    r = honest(rng, i)
    r["pattern"] = kind
    if kind == "identity_theft":
        r["bank_account"] = f"PREPAID{i:06d}"
        r["email"] = f"x{i}@fastmail.example"
        r["phone"] = f"312-555-{i % 10000:04d}"
        r["address"] = f"{rng.randint(1, 99)} Unknown Rd"
        r["filed_day"] = rng.randint(1, 10)
        r["prior"] = honest_returns[rng.randrange(
            len(honest_returns))]["prior"] or {
            "bank_account": "B", "address": "A", "email": "E",
            "phone": "P"}
    elif kind == "overstated_withholding":
        if rng.random() < 0.5:
            r["withholding"] = round(r["wages"] * rng.uniform(.5, .9), 2)
        else:
            r["other_withholding"] = round(rng.uniform(4000, 12000), 2)
    elif kind == "plateau_sch_c":
        n = max(1, len(r["child_ids"]))
        r["child_ids"] = [f"K{i:05d}{j}" for j in range(n)]
        r["wages"], r["withholding"] = 0.0, 0.0
        net = float(rng.randrange(17900, 23300, 100) if n > 1 else
                    rng.randrange(12800, 23300, 100))
        if rng.random() < 0.4:
            net += rng.choice([37.0, 61.0, 88.0])
        r["sch_c_gross"], r["sch_c_expenses"] = net, 0.0
        r["sch_c_net"], r["form1099k"] = net, 0.0
        r["filing_status"] = "hoh"
    elif kind == "unavailable_credit":
        r["unavailable_credit"] = round(rng.uniform(3000, 18000), 2)
    elif kind == "fake_2439":
        r["form2439"] = round(rng.uniform(2000, 25000), 2)
        r["form2439_payer"] = f"{rng.randint(10, 99)}-{rng.randint(1000000, 9999999)}"
        if rng.random() < 0.3:      # falsely tied to a real fund
            r["form2439_payer"] = "41-6011702"
    elif kind == "duplicate_dependent":
        donors = [h for h in honest_returns if h["child_ids"]]
        d = donors[rng.randrange(len(donors))]
        r["child_ids"] = list(d["child_ids"][:1]) + r["child_ids"][:1]
        if r["filing_status"] == "single":
            r["filing_status"] = "hoh"
    elif kind == "account_mill":
        r["bank_account"] = f"MILL{k // 5}"
        r["filed_day"] = rng.randint(1, 20)
    elif kind == "hidden_1099k":
        if r["sch_c_gross"] == 0:
            g = round(rng.lognormvariate(10.2, 0.4), 2)
            r["sch_c_gross"], r["sch_c_expenses"] = g, round(g * .3, 2)
            r["sch_c_net"] = round(g * .7, 2)
        r["form1099k"] = round(r["sch_c_gross"] * rng.uniform(1.6, 3), 2)
    return _tax(r)


def season(seed=49, n_honest=2000, per_pattern=15):
    rng = random.Random(seed)
    hon = [honest(rng, i) for i in range(n_honest)]
    # separated parents who both list a child: honest duplicates
    for j in range(6):
        a, b = hon[10 + 2 * j], hon[11 + 2 * j]
        if a["child_ids"]:
            b["child_ids"] = list(a["child_ids"][:1]) + b["child_ids"]
            _tax(b)
    fr = []
    i = n_honest
    for kind in PATTERNS:
        for k in range(per_pattern):
            fr.append(fraud(rng, i, kind, hon, k))
            i += 1
    out = hon + fr
    rng.shuffle(out)
    return out
