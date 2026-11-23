"""Northbridge's 2025 provision package (figures from Chapter 12's
northbridge_provision.py) and ten seeded defects. Four seeds are
"consistent": the wrong figure flows through every total, so only a
check against an outside fact (a rate table, a limit, a date) fails.
Synthetic data, USD.
"""
import copy

CLEAN = {
    "pretax_by_entity": {"US incl. Leeds branch": "4100000",
                         "India": "480000", "GmbH": "1100000"},
    "tb_pretax": "5680000",
    "tb": {"fixed_assets_net": "6300000", "accrued_bonuses": "310000",
           "receivables_net": "10540000"},
    "opening_diffs": [
        {"name": "fixed assets", "kind": "asset", "book": "6000000",
         "tax": "4500000", "tb_account": "fixed_assets_net"},
        {"name": "accrued bonuses", "kind": "liability",
         "book": "280000", "tax": "0", "tb_account": "accrued_bonuses"},
        {"name": "receivables", "kind": "asset", "book": "9850000",
         "tax": "10000000", "tb_account": "receivables_net"}],
    "closing_diffs": [
        {"name": "fixed assets", "kind": "asset", "book": "6300000",
         "tax": "3900000", "tb_account": "fixed_assets_net"},
        {"name": "accrued bonuses", "kind": "liability",
         "book": "310000", "tax": "0", "tb_account": "accrued_bonuses"},
        {"name": "receivables", "kind": "asset", "book": "10540000",
         "tax": "10800000", "tb_account": "receivables_net"}],
    "enacted": {"US": "0.21", "UK": "0.25", "IN": "0.25168",
                "DE": "0.30"},
    "rates_used": {"US": "0.21", "UK": "0.25", "IN": "0.25168",
                   "DE": "0.30"},
    "current": {"US": "463800", "STATE": "140000", "UK": "125000",
                "IN": "120806.40", "DE": "330000"},
    "gl": {"current": "1179606.40", "deferred": "159600",
           "total": "1339206.40"},
    "rate_rec": [
        ["State taxes, net of federal benefit", "110600"],
        ["India rate differential", "20006.40"],
        ["Germany rate differential", "99000"],
        ["UK branch tax not creditable", "20000"],
        ["Research credit", "-120000"],
        ["Nondeductible meals and penalties", "16800"]],
    "payable": {"opening": "40000", "payments": "450000",
                "closing": "53800"},
    "ftc": {"claimed": "105000", "limit": "105000",
            "foreign_tax": "125000"},
    "bonus": {"paid": "2026-03-20", "deadline": "2026-03-15",
              "added_back": True},
}


def _rec(p, label, amt):
    for row in p["rate_rec"]:
        if row[0] == label:
            row[1] = amt


def _gl(p, delta_current):
    from decimal import Decimal as D
    for k in ("current", "total"):
        p["gl"][k] = str(D(p["gl"][k]) + D(delta_current))


def s01(p): p["pretax_by_entity"]["GmbH"] = "1010000"
def s02(p): p["closing_diffs"][0]["book"] = "6030000"
def s03(p): p["gl"]["deferred"] = "156900"


def s04(p):                       # consistent: India at 25%
    p["rates_used"]["IN"] = "0.25"
    p["current"]["IN"] = "120000"
    _gl(p, "-806.40")
    _rec(p, "India rate differential", "19200")


def s05(p): _rec(p, "Research credit", "120000")
def s06(p): p["payable"]["payments"] = "0"
def s07(p): p["bonus"]["paid"] = "2026-03-10"


def s08(p):                       # consistent: FTC above the limit
    p["ftc"]["claimed"] = "125000"
    p["current"]["US"] = "443800"
    _gl(p, "-20000")
    _rec(p, "UK branch tax not creditable", "0")
    p["payable"]["closing"] = "33800"


def s09(p): _rec(p, "State taxes, net of federal benefit", "140000")


def s10(p):                       # consistent: trade tax left out
    p["rates_used"]["DE"] = "0.15825"
    p["current"]["DE"] = "174075"
    _gl(p, "-155925")
    _rec(p, "Germany rate differential", "-56925")


SEEDS = [
    ("S01", "GmbH pretax keyed as 1,010,000", s01),
    ("S02", "fixed assets book keyed as 6,030,000", s02),
    ("S03", "deferred expense posted as 156,900", s03),
    ("S04", "India at 25% throughout (consistent)", s04),
    ("S05", "research credit sign flipped in the rate rec", s05),
    ("S06", "payments missing from the payable roll", s06),
    ("S07", "bonus paid 10 March but still added back", s07),
    ("S08", "FTC of 125,000 above the limit (consistent)", s08),
    ("S09", "state row gross of federal benefit", s09),
    ("S10", "Germany at 15.825%, trade tax omitted (consistent)", s10),
]


def packages():
    out = [("C00", "clean", copy.deepcopy(CLEAN))]
    for sid, desc, fn in SEEDS:
        p = copy.deepcopy(CLEAN)
        fn(p)
        out.append((sid, desc, p))
    return out
