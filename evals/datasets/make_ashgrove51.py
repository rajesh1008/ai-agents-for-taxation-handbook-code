"""Generate Ashgrove-51: 51 SYNTHETIC TY2025 federal returns (no real taxpayer data).

Each case carries a 'segment' label so failures can be grouped. Gold values come from
levy.rules.ty2025, whose own worked examples are hand-checked in tests/test_ty2025_engine.py.
Run:  python -m evals.datasets.make_ashgrove51
"""
import json, random
from pathlib import Path
from levy.core.models import TaxpayerCase, FilingStatus as FS, W2, Form1099INT, Form1099DIV, Dependent
from levy.core.money import D
from levy.rules.ty2025 import compute

OUT = Path(__file__).parent / "ashgrove51"
FIRST = ["Ava", "Liam", "Noah", "Mia", "Ethan", "Zoe", "Ivy", "Leo", "Ruby", "Owen", "Aria", "Kai", "Nora", "Eli"]
EMPLOYERS = ["Hoosier Freight LLC", "Monon Health", "Circle City Software", "White River Foods", "Carmel Dental Group",
             "Fishers Logistics", "Broad Ripple Media", "Castleton Retail Inc"]
BANKS = ["Prairie Federal CU", "Old Canal Bank", "Keystone Savings"]
FUNDS = ["Meridian Index Fund", "Tippecanoe Dividend Fund"]

SEGMENTS = [  # (segment, count, status, (wage_lo, wage_hi), kids, other_deps, interest?, dividends?)
    ("single_wages", 8, FS.SINGLE, (18000, 140000), 0, 0, False, False),
    ("single_interest", 4, FS.SINGLE, (30000, 95000), 0, 0, True, False),
    ("mfj_wages_interest", 7, FS.MFJ, (60000, 230000), 0, 0, True, False),
    ("hoh_children_low", 6, FS.HOH, (9000, 32000), 1, 0, False, False),
    ("hoh_children_mid", 4, FS.HOH, (45000, 120000), 2, 0, False, False),
    ("mfj_children", 5, FS.MFJ, (70000, 180000), 2, 0, True, False),
    ("qualified_dividends", 6, None, (25000, 160000), 0, 0, True, True),
    ("ctc_phaseout", 4, None, (190000, 460000), 1, 0, False, False),
    ("other_dependents", 3, FS.MFJ, (50000, 120000), 0, 1, False, False),
    ("mfs", 2, FS.MFS, (40000, 90000), 0, 0, True, False),
    ("qss_child", 2, FS.QSS, (40000, 85000), 1, 0, False, False),
]


def money(rng, lo, hi, step=1):
    return D(rng.randrange(lo, hi, step))


def build(seed: int = 2025):
    rng = random.Random(seed)
    cases, n = [], 0
    for seg, count, status, (lo, hi), kids, others, has_int, has_div in SEGMENTS:
        for i in range(count):
            n += 1
            st = status or rng.choice([FS.SINGLE, FS.MFJ, FS.HOH] if seg == "qualified_dividends" else [FS.SINGLE, FS.MFJ])
            if seg == "ctc_phaseout":
                st = FS.MFJ if i % 2 == 0 else FS.HOH
                lo2, hi2 = ((395000, 460000) if st == FS.MFJ else (195000, 245000))
                total = money(rng, lo2, hi2)
            else:
                total = money(rng, lo, hi)
            two = st in (FS.MFJ,) and rng.random() < 0.6
            w2s = []
            if two:
                a = (total * D(rng.randrange(45, 75)) / 100).quantize(D(1))
                parts = [a, total - a]
            else:
                parts = [total]
            for p in parts:
                rate = D(rng.randrange(6, 16)) / 100 if p > 30000 else D(rng.randrange(0, 6)) / 100
                cents = D(rng.randrange(0, 100)) / 100
                w2s.append(W2(rng.choice(EMPLOYERS), p + cents, (p * rate).quantize(D("0.01"))))
            ints = [Form1099INT(rng.choice(BANKS), money(rng, 12, 2400) + D(rng.randrange(0, 100)) / 100)] if has_int else []
            divs = []
            if has_div:
                od = money(rng, 400, 9000)
                divs = [Form1099DIV(rng.choice(FUNDS), od, (od * D(rng.randrange(60, 100)) / 100).quantize(D("0.01")))]
            hoh_needs = st == FS.HOH and kids == 0
            k = max(kids, 1 if hoh_needs else 0)
            deps = [Dependent(rng.choice(FIRST), rng.randrange(1, 17)) for _ in range(k)]
            deps += [Dependent(rng.choice(FIRST), rng.randrange(17, 23)) for _ in range(others)]
            age = rng.randrange(24, 62)
            c = TaxpayerCase(f"AG-{n:03d}", 2025, st, age, min(63, age + rng.randrange(-4, 5)) if st == FS.MFJ else None,
                             w2s=w2s, interest=ints, dividends=divs, dependents=deps)
            cases.append((seg, c))
    return cases


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for seg, c in build():
        r = compute(c)
        rec = {"segment": seg, "input": c.to_dict(), "gold": r.as_fields(), "trace": r.trace}
        (OUT / f"{c.case_id}.json").write_text(json.dumps(rec, indent=2))
        index.append({"case_id": c.case_id, "segment": seg, "status": c.filing_status.value,
                      "agi": int(r.agi), "refund": int(r.refund), "owed": int(r.amount_owed)})
    (OUT / "index.json").write_text(json.dumps(index, indent=2))
    print(f"wrote {len(index)} cases to {OUT}")


if __name__ == "__main__":
    main()
