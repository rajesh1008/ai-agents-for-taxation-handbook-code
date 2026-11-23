"""Northbridge India's planning benchmark for FY 2026-27, prepared in
March 2027 with FY 2023-24 to FY 2025-26 data: 24 candidates from an
accept/reject search (synthetic companies, descriptions and figures;
any resemblance to a real company is unintended). GOLD is the
functional decision Rohan and Owen recorded before any model ran.
Amounts: OE and OP in Rs lakh.
"""
from levy.core.money import D
from levy.corporate.tp_trail import Candidate

def _y(*t):
    keys = ("FY2023-24", "FY2024-25", "FY2025-26")
    return {k: (None if v is None else (D(v[0]), D(v[1])))
            for k, v in zip(keys, t)}

RAW = [
 ("C01", "Sahyadri Design Engineering Ltd", "Provides mechanical "
  "design, drafting and CAD/CAE engineering services to automotive "
  "and industrial OEMs in Europe and the US. It does not sell "
  "products of its own.", 84, 3,
  _y((5200, 520), (5900, 610), (6600, 700)), "ACCEPT"),
 ("C02", "Tunga Castings and Machining Pvt Ltd", "Contract "
  "manufacturer of machined castings to customer drawings for "
  "pump and gearbox makers. All output is made to order for "
  "customers.", 142, 0,
  _y((11800, 940), (12600, 1150), (13400, 1210)), "ACCEPT"),
 ("C03", "Krishnaveni Pumps Ltd", "Manufactures and sells its "
  "own brand of agricultural and domestic pumps through a network "
  "of 1,400 dealers.", 310, 2,
  _y((24000, 2600), (26100, 2900), (27900, 3300)), "R_PROD"),
 ("C04", "Godavari Engineering Services Ltd", "Engineering services "
  "company offering product design, value engineering and testing "
  "support to industrial clients. Clients own all designs.", 56, 8,
  _y((4100, 470), (4500, 520), (4900, 610)), "ACCEPT"),
 ("C05", "Nilgiri SimuTech Ltd", "Provides engineering simulation "
  "services and licenses its proprietary simulation software, which "
  "contributed 34% of revenue in FY 2025-26.", 61, 1,
  _y((4400, 760), (4800, 880), (5100, 990)), "R_SW"),
 ("C06", "Vindhya Industrial Services Ltd", "Provides plant "
  "engineering and maintenance services and, through a separate "
  "division, operates a resort hotel in Goa. Segment results are "
  "not reported.", 97, 4,
  _y((7900, 600), (8400, 720), (8800, 790)), "R_DIV"),
 ("C07", "Kaveri Tooling Pvt Ltd", "Designs and manufactures press "
  "tools and dies to customer specifications for automotive "
  "suppliers.", 38, 0,
  _y((3100, 230), (3300, 280), (3500, 300)), "ACCEPT"),
 ("C08", "Mahanadi Gear Research Ltd", "Develops gear technology "
  "in-house, spends 9% of revenue on its own R&D and holds 40 "
  "patents that it licenses to gearbox makers.", 120, 2,
  _y((9000, 1700), (9600, 1880), (10100, 2050)), "R_IP"),
 ("C09", "Palar Precision Components Ltd", "Contract machining of "
  "precision shafts and housings for OEMs. During FY 2025-26 the "
  "company merged with its sister concern, Palar Forge Ltd, and "
  "restated its accounts.", 75, 6,
  _y((5600, 510), (6000, 560), (7300, 410)), "R_EXT"),
 ("C10", "Narmada CAD Services Pvt Ltd", "Offers outsourced CAD "
  "modelling, detailing and documentation services for capital "
  "equipment manufacturers.", 22, 0,
  _y((1700, 140), (1900, 170), (2000, 190)), "ACCEPT"),
 ("C11", "Shivalik Drives Ltd", "Manufactures industrial drives and "
  "motors sold under the Shivalik brand to distributors and "
  "end users.", 450, 5,
  _y((36000, 2900), (38500, 3300), (40800, 3500)), "R_PROD"),
 ("C12", "Penna Engineering Solutions Ltd", "Provides engineering "
  "design and build-to-print contract manufacturing for "
  "industrial customers; it has no proprietary products.", 133, 31,
  _y((10500, 900), (11200, 1010), (12000, 1060)), "ACCEPT"),
 ("C13", "Tapti Design Labs Ltd", "Engineering design services "
  "company serving the rail and industrial sectors. A fire at its "
  "Nashik office in August 2025 destroyed records and halted work "
  "for four months.", 44, 0,
  _y((3500, 330), (3800, 360), (3400, -90)), "R_EXT"),
 ("C14", "Brahmaputra Machine Works Ltd", "Contract manufacturer "
  "of fabricated and machined assemblies to customer drawings for "
  "heavy-equipment OEMs.", 205, 3,
  _y((17200, 1250), (18300, 1420), (19100, 1530)), "ACCEPT"),
 ("C15", "Sabari Analytics Ltd", "Develops and sells a "
  "subscription software product for maintenance planning in "
  "factories, with implementation services.", 29, 0,
  _y((2100, 380), (2400, 430), (2700, 520)), "R_SW"),
 ("C16", "Chambal Engineering Pvt Ltd", "Engineering services "
  "company providing mechanical and electrical design to OEMs.",
  7, 0, _y((560, 40), (590, 45), (610, 48)), "ACCEPT"),
 ("C17", "Ken Fabrication Ltd", "Contract fabrication and machining "
  "services for industrial customers.", 66, 2,
  _y((5600, -120), (5800, -60), (6000, 150)), "ACCEPT"),
 ("C18", "Mahi Technical Services Ltd", "Provides engineering "
  "documentation, technical publications and design support to "
  "aerospace and industrial clients.", 51, 0,
  _y((4000, 390), None, None), "ACCEPT"),
 ("C19", "Sharavati Engineering Ltd", "Engineering design and "
  "analysis services for industrial machinery makers; reports a "
  "single engineering services segment.", 112, 4,
  _y((8800, 940), (9400, 1030), (9900, 1120)), "ACCEPT"),
 ("C20", "Betwa Industries Ltd", "Group with businesses in textiles, "
  "real estate development and engineering services; segment "
  "information is not disclosed.", 280, 7,
  _y((22000, 1500), (23500, 1650), (24600, 1720)), "R_DIV"),
 ("C21", "Kosi Precision Pvt Ltd", "Contract manufacturer of "
  "precision turned parts to customer drawings for automotive and "
  "industrial clients.", 48, 1,
  _y((3900, 260), (4200, 300), (4400, 330)), "ACCEPT"),
 ("C22", "Indravati Motion Ltd", "Designs, manufactures and sells "
  "its own range of linear motion products under the Indravati "
  "name, and provides some design services.", 91, 3,
  _y((7000, 820), (7600, 900), (8100, 990)), "R_PROD"),
 ("C23", "Pamba Engineering Services Ltd", "Provides product "
  "engineering, testing and validation services to industrial "
  "OEMs. It holds no patents and owns no product designs.", 69, 2,
  _y((5300, 600), (5700, 640), (6200, 720)), "ACCEPT"),
 ("C24", "Subansiri Gearcraft Ltd", "Contract manufacturer of gears "
  "and gearbox housings to customer specifications for "
  "industrial clients.", 158, 9,
  _y((12800, 1080), (13500, 1190), (14300, 1260)), "ACCEPT"),
]
CANDIDATES = [Candidate(c, n, d, D(r), D(p), y)
              for c, n, d, r, p, y, _ in RAW]
GOLD = {c: g for c, _, _, _, _, _, g in RAW}
TESTED_OE = D(4600)         # Northbridge India FY 2026-27 forecast, lakh
TESTED_NCP = D("0.081")     # forecast net cost plus


if __name__ == "__main__":
    from levy.corporate.tp import india_range, adjustment
    from levy.corporate.tp_trail import quant_screens, weighted_pli
    q = {c.cid: quant_screens(c) for c in CANDIDATES}
    for c in CANDIDATES:
        failed = [k for k, v in q[c.cid].items() if not v]
        print(c.cid, ",".join(failed) or "-", GOLD[c.cid],
              f"{weighted_pli(c.years):.2%}")
    acc = [weighted_pli(c.years) for c in CANDIDATES
           if all(q[c.cid].values()) and GOLD[c.cid] == "ACCEPT"]
    r = india_range(acc)
    a = adjustment(TESTED_NCP, r, TESTED_OE)
    print(f"{len(acc)} accepted; range {r['low']:.2%} to {r['high']:.2%},"
          f" median {r['median']:.2%}; adjustment {a['adjustment']:.2f}"
          " lakh")
