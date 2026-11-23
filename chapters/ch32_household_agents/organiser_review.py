"""Hand review of Experiment 4 against the code's 14 expected documents for the Carters.

Labels by Owen, 9 August 2027. HIT: the item is on the model's list with the right form or
record. PARTIAL: named, but missing what the return needs (the provider's TIN). MISS: absent,
or named as the wrong form (the 1099-DA listed as a 1099-B). EXTRA: items for situations the
Carters do not have.

Run from code/:  python -m chapters.ch32_household_agents.organiser_review
"""
GOLD = ["W-2 Corwin", "W-2 Tessellate", "RSU supplemental", "1099-INT", "1099-DIV",
        "1099-B Fidelis", "1099-DA Keystone", "basis records", "rental records", "1098",
        "care provider", "1099-Q", "1098-T", "QMID"]
LABELS = {
    0: {"HIT": ["W-2 Corwin", "W-2 Tessellate", "1099-INT", "1099-DIV", "1099-B Fidelis",
                "basis records", "rental records", "1098", "1099-Q", "1098-T"],
        "PARTIAL": ["care provider"],
        "MISS": ["RSU supplemental", "1099-DA Keystone", "QMID"],
        "EXTRA": ["1098-E student loan interest"]},
    1: {"HIT": ["W-2 Corwin", "W-2 Tessellate", "1099-INT", "1099-DIV", "1099-B Fidelis",
                "rental records", "1098", "1098-T"],
        "PARTIAL": ["care provider"],
        "MISS": ["RSU supplemental", "1099-DA Keystone", "basis records", "1099-Q", "QMID"],
        "EXTRA": ["1098-E", "K-1", "qualified business income records"]},
    2: {"HIT": ["W-2 Corwin", "W-2 Tessellate", "1099-INT", "1099-DIV", "1099-B Fidelis",
                "rental records", "1098", "1099-Q", "1098-T"],
        "PARTIAL": ["care provider"],
        "MISS": ["RSU supplemental", "1099-DA Keystone", "basis records", "QMID"],
        "EXTRA": ["1098-E", "1095-A/B/C"]},
}
REASONS = {
    "RSU supplemental": "the W-2 alone gives no basis for the vested shares; the 1099-B shows 0",
    "1099-DA Keystone": "listed as a 1099-B in all three samples; 2025 is the first 1099-DA year",
    "QMID": "'manufacturer certification' is the pre-2025 rule; 2025 property needs the QMID",
    "care provider": "receipts named; the provider's name, address and TIN are what Form 2441 needs",
}


def summary():
    out = []
    for s, lab in LABELS.items():
        assert sorted(lab["HIT"] + lab["PARTIAL"] + lab["MISS"]) == sorted(GOLD), s
        out.append({"sample": s, "hit": len(lab["HIT"]), "partial": len(lab["PARTIAL"]),
                    "miss": len(lab["MISS"]), "extra": len(lab["EXTRA"])})
    return out


if __name__ == "__main__":
    for r in summary():
        print(r)
