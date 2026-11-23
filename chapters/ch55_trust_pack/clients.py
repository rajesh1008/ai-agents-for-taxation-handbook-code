"""Ashgrove's 2028 client list for the trust pack (synthetic).

4,950 clients: 4,300 individuals filing Form 1040 (the FTC consumer
count of Chapter 53) and 650 business and fiduciary clients. Totals
taken from earlier chapters: 1,180 clients with pages reviewed in Pune
and 4,356 with model calls (Chapter 51); 38 EU and 9 UK residents
(Chapter 53); 118 Colorado and 6 Utah residents (Chapter 54). Joint
filers (2,410) and the business form mix are this chapter's
assumptions. Assignment is seeded, so the same client always gets the
same attributes.
"""
import random

from levy.trust.letter import Client

EU_COUNTRIES = ["DE"] * 14 + ["FR"] * 8 + ["NL"] * 6 + ["IE"] * 5 \
    + ["ES"] * 5


def clients(seed=55):
    rng = random.Random(seed)
    forms = ["1040"] * 4300 + ["1120S"] * 260 + ["1065"] * 210 \
        + ["1120"] * 110 + ["1041"] * 70
    ids = list(range(4950))
    ind = ids[:4300]
    joint = set(rng.sample(ind, 2410))
    pune = set(rng.sample(ids, 1180))
    model = set(rng.sample(ids, 4356))
    abroad = rng.sample(ind, 47 + 118 + 6)
    res = {}
    for i, c in zip(abroad[:38], EU_COUNTRIES):
        res[i] = c
    for i in abroad[38:47]:
        res[i] = "GB"
    for i in abroad[47:165]:
        res[i] = "US-CO"
    for i in abroad[165:]:
        res[i] = "US-UT"
    out = []
    for i in ids:
        systems = {"S01", "S02", "S05"}
        if rng.random() < 0.62:
            systems.add("S03")
        if rng.random() < 0.18:
            systems.add("S04")
        if rng.random() < 0.40:
            systems.add("S09")
        if rng.random() < 0.11:
            systems.add("S11")
        out.append(Client(f"C{i:04d}", forms[i], i in joint,
                          res.get(i, "US-IN"), i in pune,
                          frozenset(systems), i in model))
    return out
