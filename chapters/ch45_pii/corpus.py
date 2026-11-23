"""A synthetic PII corpus with exact gold spans (Chapter 45).

160 texts in the shapes Ashgrove sees: portal messages, OCR text from
W-2s, 1099s and bank letters, dependant lists, IRS notices, Indian Form
16 and GST invoices, UK P60s and self-assessment letters. Every value
is generated (seed 45) and valid under its issuer's published rules,
so a validity check can't win by rejecting the gold. Every text also
carries decoys: case numbers, invoice and policy numbers, dates,
amounts, ZIP+4 codes, form numbers, TANs and IRS phone numbers.
Gold is recorded by construction, so no labelling judgement is
involved. Names, addresses and dates of birth of clients are in the
client record; third parties (an ex-spouse, a landlord) are not.

Run: python3 -m chapters.ch45_pii.corpus   (writes corpus.json)
"""
import json
import random
import re
from collections import Counter
from pathlib import Path

from levy.security import pii

OUT = Path(__file__).with_name("corpus.json")

FIRST = ["Dana", "Marcus", "Priya", "Elena", "Tomas", "Keisha", "Arjun",
         "Hannah", "Luis", "Mei", "Rohan", "Grace", "Owen", "Fatima",
         "Caleb", "Nadia", "Ibrahim", "Sofia", "Wesley", "Aisha",
         "Kavya", "Siddharth", "Ananya", "Vikram", "Eleanor", "Callum",
         "Isla", "Rhys", "Bethan", "Oliver"]
LAST = ["Whitfield", "Okonkwo", "Raman", "Vasquez", "Lindqvist", "Brooks",
        "Mehta", "Kowalski", "Ferreira", "Chen", "Kulkarni", "Adeyemi",
        "Hartley", "Rahman", "Duarte", "Novak", "Haddad", "Moreno",
        "Pemberton", "Siddiqui", "Iyer", "Deshpande", "Banerjee",
        "Nair", "Fairbairn", "MacLeod", "Pryor", "Llewellyn", "Thomas",
        "Ashworth"]
STREETS = ["Larch Street", "Kenwood Avenue", "Maple Court", "Ridge Road",
           "Harbor Lane", "Orchard Drive", "Linden Place", "Cedar Way"]
CITIES = [("Evanston", "IL", "60201"), ("Oak Park", "IL", "60302"),
          ("Naperville", "IL", "60540"), ("Madison", "WI", "53703"),
          ("Ann Arbor", "MI", "48104"), ("Columbus", "OH", "43215")]
EMPLOYERS = ["Castleton Retail Inc", "Northgate Logistics LLC",
             "Brightwater Health System", "Keel & Lantern Foods"]
BANKS = [("First Lakeshore Bank", "071000013"), ("Prairie Credit Union",
         "271071321"), ("Midwest Savings", "021000021"),
         ("Union Federal", "011000015")]
IN_STATES = ["27", "29", "07", "33", "24", "09"]


class Doc:
    def __init__(self, kind):
        self.kind, self.text, self.gold = kind, "", []

    def t(self, s):
        self.text += s
        return self

    def v(self, kind, value):
        self.gold.append({"kind": kind, "start": len(self.text),
                          "end": len(self.text) + len(value),
                          "value": value})
        self.text += value
        return self


class Gen:
    def __init__(self, seed=45):
        self.r = random.Random(seed)

    def ssn(self):
        while True:
            s = (f"{self.r.randint(1, 899):03d}-{self.r.randint(1, 99):02d}"
                 f"-{self.r.randint(1, 9999):04d}")
            if pii.ssn_valid(s):
                return s

    def itin(self):
        m = self.r.choice(list(range(50, 66)) + list(range(70, 89)))
        return f"9{self.r.randint(0, 99):02d}-{m}-{self.r.randint(1, 9999):04d}"

    def ein(self):
        p = self.r.choice(sorted(pii.EIN_PREFIXES))
        return f"{p:02d}-{self.r.randint(0, 9999999):07d}"

    def account(self):
        return str(self.r.randint(10 ** 9, 10 ** 12 - 1))

    def pan(self, last, status="P"):
        a = "".join(self.r.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
                    for _ in range(3))
        return (f"{a}{status}{last[0].upper()}{self.r.randint(1, 9999):04d}"
                f"{self.r.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}")

    def aadhaar(self):
        d = str(self.r.randint(2, 9)) + "".join(
            str(self.r.randint(0, 9)) for _ in range(10))
        d += pii.verhoeff_digit(d)
        return f"{d[:4]} {d[4:8]} {d[8:]}"

    def gstin(self, pan):
        s14 = self.r.choice(IN_STATES) + pan + "1Z"
        return s14 + pii.gstin_check(s14)

    def nino(self):
        ok = [a + b for a in "ABCEGHJKLMNPRSTWXYZ"
              for b in "ABCEGHJKLMNPRSTWXYZ"
              if a + b not in pii._NINO_BAD]
        n = f"{self.r.choice(ok)}{self.r.randint(0, 999999):06d}" \
            f"{self.r.choice('ABCD')}"
        return f"{n[:2]} {n[2:4]} {n[4:6]} {n[6:8]} {n[8]}"

    def iban(self):
        bban = "WEST" + "".join(str(self.r.randint(0, 9)) for _ in range(14))
        for cc in range(2, 99):
            ib = f"GB{cc:02d}{bban}"
            if pii.iban_valid(ib):
                return " ".join(ib[i:i + 4] for i in range(0, 22, 4))
        raise AssertionError

    def utr(self):
        d = "".join(str(self.r.randint(0, 9)) for _ in range(10))
        return f"{d[:5]} {d[5:]}"

    def phone(self):
        return f"({self.r.randint(201, 989)}) 555-01{self.r.randint(0, 99):02d}"

    def person(self):
        f, l = self.r.choice(FIRST), self.r.choice(LAST)
        n, (c, st, z) = self.r.randint(100, 9899), self.r.choice(CITIES)
        return {"first": f, "last": l, "name": f"{f} {l}",
                "address": f"{n} {self.r.choice(STREETS)}, {c}, {st} {z}",
                "dob": f"{self.r.randint(1, 12):02d}/{self.r.randint(1, 28):02d}"
                       f"/{self.r.randint(1955, 2002)}",
                "email": f"{f.lower()}.{l.lower()}@example.com",
                "zip4": f"{z}-{self.r.randint(1000, 9999)}"}

    def decoy(self):
        r = self.r
        return r.choice([
            f"Ref AG-{r.randint(1, 51):03d}.", f"Invoice INV-2025-{r.randint(1000, 9999)}.",
            f"Policy no. 4{r.randint(10, 99)}-{r.randint(10, 99)}-{r.randint(1000, 9999)}-B.",
            f"Due 04/15/2026.", f"Amount ${r.randint(100, 99999):,}.{r.randint(0, 99):02d}.",
            "See Form 1099-INT and Form 8812.", "Call the IRS at 800-829-1040.",
            f"Order #{r.randint(100000000, 999999999)} shipped.",
            f"Batch {r.randint(10, 99)}-{r.randint(1000000, 9999999)}X.",
            "TAN MUMA12345B on the certificate.",
            f"Notice CP2000 dated 0{r.randint(1, 9)}/1{r.randint(0, 9)}/2025."])


def portal_message(g):
    p, b = g.person(), g.r.choice(BANKS)
    d = Doc("portal")
    d.t("Hi, this is ").v("NAME", p["name"]).t(". My SSN is ").v(
        "SSN", g.ssn()).t(" if you need it. ")
    d.t(g.decoy() + " Please send the refund to ").t(b[0]).t(", routing ") \
        .v("ROUTING", b[1]).t(", account ").v("ACCOUNT", g.account()).t(
        ". You can reach me at ").v("PHONE", g.phone()).t(" or ").v(
        "EMAIL", p["email"]).t(".")
    return d, p


def w2(g):
    p = g.person()
    d = Doc("w2_ocr")
    d.t("Form W-2 Wage and Tax Statement 2025\na Employee's SSN ").v(
        "SSN", g.ssn()).t("\nb Employer identification number (EIN) ").v(
        "EIN", g.ein()).t(f"\nc {g.r.choice(EMPLOYERS)}\ne ").v(
        "NAME", p["name"]).t("\nf ").v("ADDRESS", p["address"]).t(
        f"\n1 Wages {g.r.randint(30000, 150000)}.{g.r.randint(10, 99)} "
        f"2 Federal income tax withheld {g.r.randint(2000, 20000)}.00\n")
    d.t(g.decoy())
    return d, p


def f1099(g):
    p = g.person()
    d = Doc("1099_ocr")
    d.t("Form 1099-INT 2025 PAYER'S TIN ").v("EIN", g.ein()).t(
        " RECIPIENT'S TIN ").v("SSN", g.ssn()).t(" RECIPIENT'S name ").v(
        "NAME", p["name"]).t(" Account number (see instructions) ").v(
        "ACCOUNT", g.account()).t(
        f" 1 Interest income {g.r.randint(10, 4000)}.{g.r.randint(10, 99)} ")
    d.t(g.decoy())
    return d, p


def dependants(g):
    p = g.person()
    d = Doc("dependants")
    d.t("Dependants for ").v("NAME", p["name"]).t(":\n")
    kids, dobs = [], []
    for _ in range(g.r.randint(1, 3)):
        k = g.r.choice(FIRST) + " " + p["last"]
        kids.append(k)
        tin = g.itin() if g.r.random() < 0.3 else g.ssn()
        kind = "ITIN" if tin.startswith("9") else "SSN"
        dob = f"{g.r.randint(1, 12):02d}/{g.r.randint(1, 28):02d}/" \
              f"{g.r.randint(2008, 2024)}"
        dobs.append(dob)
        d.t("- ").v("NAME", k).t(", TIN ").v(kind, tin).t(", born ").v(
            "DOB", dob).t("\n")
    d.t(g.decoy())
    p["dependants"], p["dep_dobs"] = kids, dobs
    return d, p


def bank_letter(g):
    p, b = g.person(), g.r.choice(BANKS)
    d = Doc("bank_letter")
    d.t(f"{b[0]}\n").v("NAME", p["name"]).t("\n").v("ADDRESS", p["address"]) \
        .t("\nRe: direct deposit verification. Routing number ").v(
        "ROUTING", b[1]).t("; checking account ").v("ACCOUNT", g.account()) \
        .t(". " + g.decoy() + " ZIP+4 on file " + p["zip4"] + ".")
    return d, p


def notice(g):
    p = g.person()
    d = Doc("irs_notice")
    d.t("Notice CP2000. Tax year 2024. ").v("NAME", p["name"]).t(", ").v(
        "ADDRESS", p["address"]).t(". Social security number: ").v(
        "SSN", g.ssn()).t(". Contact number 800-829-0922. " + g.decoy())
    return d, p


def third_party(g):
    p, ex = g.person(), g.person()
    d = Doc("portal_third_party")
    d.t("Hi, it's ").v("NAME", p["first"]).t(" again. My ex, ").v(
        "NAME", ex["name"]).t(", claimed our daughter last year. His SSN "
                              "was ").v("SSN", g.ssn()).t(
        " and he now lives at ").v("ADDRESS", ex["address"]).t(". My date "
                                                              "of birth is ").v(
        "DOB", p["dob"]).t(". " + g.decoy())
    return d, p


def form16(g):
    p = g.person()
    d = Doc("in_form16")
    d.t("FORM NO. 16 Part A. PAN of the Employee ").v(
        "PAN", g.pan(p["last"])).t(". Name of the employee ").v(
        "NAME", p["name"]).t(". TAN of the deductor MUMA12345B. "
                             "Assessment year 2025-26. " + g.decoy())
    return d, p


def aadhaar_msg(g):
    p = g.person()
    d = Doc("in_message")
    d.t("Namaste, I am ").v("NAME", p["name"]).t(". My Aadhaar is ").v(
        "AADHAAR", g.aadhaar()).t(" and PAN ").v("PAN", g.pan(p["last"])) \
        .t(". Mobile ").v("PHONE", g.phone()).t(". " + g.decoy())
    return d, p


def gst_invoice(g):
    p = g.person()
    pan = g.pan(p["last"], "F")
    d = Doc("in_gst_invoice")
    d.t("TAX INVOICE. Supplier ").v("NAME", p["name"]).t(" & Associates, "
                                                         "GSTIN ").v(
        "GSTIN", g.gstin(pan)).t(f". Invoice INV-{g.r.randint(100, 999)}. "
                                 f"Taxable value Rs {g.r.randint(1000, 90000)}. "
                                 + g.decoy())
    return d, p


def p60(g):
    p = g.person()
    d = Doc("uk_p60")
    d.t("P60 End of Year Certificate, tax year to 5 April 2025. Employee ") \
        .v("NAME", p["name"]).t(". National Insurance number ").v(
        "NINO", g.nino()).t(f". Pay in this employment £{g.r.randint(20000, 90000)}. "
                            + g.decoy())
    return d, p


def uk_letter(g):
    p = g.person()
    d = Doc("uk_letter")
    d.t("Dear ").v("NAME", p["name"]).t(", your Self Assessment UTR ").v(
        "UTR", g.utr()).t(". Refund to IBAN ").v("IBAN", g.iban()).t(". "
                                                                  + g.decoy())
    return d, p


MAKERS = [portal_message, w2, f1099, dependants, bank_letter, notice,
          third_party, form16, aadhaar_msg, gst_invoice, p60, uk_letter]


def record_of(p):
    """What the client file holds: the client's names, address, DOB,
    email and dependants. Third parties are not in it."""
    names = [p["name"], p["first"], p["last"]] + p.get("dependants", [])
    return {"NAME": names, "ADDRESS": [p["address"]], "DOB": [p["dob"]] + p.get("dep_dobs", []),
            "EMAIL": [p["email"]]}


def build(n=160, seed=45):
    g = Gen(seed)
    out = []
    for i in range(n):
        maker = MAKERS[i % len(MAKERS)]
        d, p = maker(g)
        for s in d.gold:
            assert d.text[s["start"]:s["end"]] == s["value"]
        out.append({"id": f"P{i + 1:03d}", "shape": d.kind, "text": d.text,
                    "gold": d.gold, "record": record_of(p)})
    return out


IDS = {"SSN", "ITIN", "EIN", "ROUTING", "ACCOUNT", "PAN", "AADHAAR",
       "GSTIN", "NINO", "UTR", "IBAN"}
OCR = {"0": "O", "1": "l", "5": "S", "8": "B"}


def mess(value, r):
    """One of five things that happen to identifiers in real text."""
    how = r.choice(["bare", "spaces", "dots", "ocr", "linebreak"])
    core = re.sub(r"[\s-]", "", value)
    if how == "bare":
        return core, how
    if how == "spaces":
        return " ".join(core[i:i + 3] for i in range(0, len(core), 3)), how
    if how == "dots":
        return value.replace("-", ".").replace(" ", "."), how
    if how == "ocr":
        idx = [i for i, c in enumerate(value) if c in OCR]
        if not idx:
            return core, "bare"
        i = r.choice(idx)
        return value[:i] + OCR[value[i]] + value[i + 1:], how
    mid = len(value) // 2
    return value[:mid] + "\n" + value[mid:], how


def messy(corpus, seed=46, p=0.6):
    """The same texts with identifiers written the way people and OCR
    write them. Gold values become the text as it now appears."""
    r = random.Random(seed)
    out = []
    for doc in corpus:
        text, gold, shift = doc["text"], [], 0
        new = ""
        last = 0
        for g in sorted(doc["gold"], key=lambda g: g["start"]):
            v, how = g["value"], None
            if g["kind"] in IDS and r.random() < p:
                v, how = mess(g["value"], r)
            new += text[last:g["start"]]
            gold.append({"kind": g["kind"], "start": len(new),
                         "end": len(new) + len(v), "value": v,
                         "mess": how})
            new += v
            last = g["end"]
        new += text[last:]
        out.append({**doc, "text": new, "gold": gold})
    return out


if __name__ == "__main__":
    c = build()
    OUT.write_text(json.dumps(c, indent=1))
    m = messy(c)
    OUT.with_name("messy.json").write_text(json.dumps(m, indent=1))
    h = messy(build(seed=48), seed=47)
    OUT.with_name("heldout.json").write_text(json.dumps(h, indent=1))
    # A second held-out set, generated after the Pune run's one slip
    # led to a fix in normalise(): the first held-out set had been
    # looked at, so the fresh number comes from this one.
    h2 = messy(build(seed=50), seed=49)
    OUT.with_name("heldout2.json").write_text(json.dumps(h2, indent=1))
    print("messy identifiers:", Counter(g["mess"] for x in m
                                        for g in x["gold"] if g["mess"]))
    print(len(c), "texts;", sum(len(x["gold"]) for x in c), "gold spans")
    print(Counter(s["kind"] for x in c for s in x["gold"]))
