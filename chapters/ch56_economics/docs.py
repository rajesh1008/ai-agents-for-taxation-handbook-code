"""Synthetic source documents for Experiment 2 (Chapter 56).

24 households, each with a W-2, a 1099-INT and a 1099-DIV. Each document
is rendered 'clean' (one labelled box per line, as a payroll export or
a broker's download gives it) or 'messy' (run-together text as an OCR
pass over a photographed form gives it). Two documents have a box
missing on purpose. Seed 56; the truth is kept with each document.
"""
import random

FIELDS = {
    "W-2": [("wages", "Box 1 Wages, tips, other compensation"),
            ("fed_wh", "Box 2 Federal income tax withheld"),
            ("ss_wages", "Box 3 Social security wages"),
            ("medicare_wages", "Box 5 Medicare wages and tips")],
    "1099-INT": [("interest", "Box 1 Interest income"),
                 ("int_fed_wh", "Box 4 Federal income tax withheld")],
    "1099-DIV": [("ordinary_div", "Box 1a Total ordinary dividends"),
                 ("qualified_div", "Box 1b Qualified dividends")],
}
SS_BASE = 176_100  # 2025 social security wage base (SSA)


def _money(x):
    return f"{x:,.2f}"


def _truth(rng, kind):
    if kind == "W-2":
        w = round(rng.uniform(28_000, 240_000), 2)
        med = round(w * rng.uniform(1.0, 1.08), 2)
        ss = min(med, SS_BASE)
        return {"wages": w, "fed_wh": round(w * rng.uniform(.07, .2), 2),
                "ss_wages": ss, "medicare_wages": med}
    if kind == "1099-INT":
        i = round(rng.uniform(12, 6_000), 2)
        return {"interest": i, "int_fed_wh": 0.0}
    o = round(rng.uniform(40, 18_000), 2)
    return {"ordinary_div": o, "qualified_div": round(o * rng.uniform(.4, 1), 2)}


def _clean(kind, payer, t):
    lines = [f"Form {kind}  Tax year 2025", f"Payer: {payer}"]
    for k, label in FIELDS[kind]:
        if k in t:
            lines.append(f"{label}: {_money(t[k])}")
    return "\n".join(lines)


def _messy(rng, kind, payer, t):
    bits = []
    items = [(k, label) for k, label in FIELDS[kind] if k in t]
    rng.shuffle(items)
    for k, label in items:
        short = label.split(" ", 2)[2].lower().replace(",", "")
        num = label.split(" ")[1]
        amt = _money(t[k]).replace(",", rng.choice([",", " ", ""]))
        bits.append(f"{num} {short} {amt}")
    noise = rng.choice(["OMB No. 1545-0008", "Copy B To Be Filed",
                        "VOID  CORRECTED", "This information is being "
                        "furnished to the IRS"])
    return (f"{kind.lower()} 2025 {payer.upper()} {noise} "
            + " ".join(bits))


def build(seed=56, n=24, messy_share=0.3):
    rng = random.Random(seed)
    payers = ["Harmon Logistics", "Ridgeway Health", "First Prairie Bank",
              "Calder Brokerage", "Mill Creek Credit Union", "Oakline Co"]
    docs = []
    for h in range(1, n + 1):
        for kind in FIELDS:
            t = _truth(rng, kind)
            payer = rng.choice(payers)
            messy = rng.random() < messy_share
            docs.append({"household": f"H{h:02d}", "kind": kind,
                         "payer": payer, "messy": messy, "truth": t})
    # two documents lose a box, as a torn or partial scan would
    for i, k in ((3, "fed_wh"), (41, "qualified_div")):
        docs[i]["truth"] = {a: b for a, b in docs[i]["truth"].items()
                            if a != k}
        docs[i]["incomplete"] = True
    for d in docs:
        d["text"] = (_messy(rng, d["kind"], d["payer"], d["truth"])
                     if d["messy"] else _clean(d["kind"], d["payer"],
                                               d["truth"]))
    return docs
