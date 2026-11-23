"""Assemble the Carters' 2026 packet under a budget and report what went in.

    python -m chapters.ch20_context.carters_packet
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from levy.context import rulebook
from levy.context.budget import assemble, BudgetError
from levy.context.defensive import scan, spotlight
from levy.context.freshness import stale
from levy.context.memory import ClientMemory, Memory
from levy.context.packet import Section, packet_log

HERE = Path(__file__).parent
TODAY = date(2027, 1, 25)

TAX_YEAR_2026 = """Pack us-federal-2026 v1.0 (Rev. Proc. 2025-32; OBBBA amendments).
Standard deduction: single 16,100; MFJ 32,200; HoH 24,150.
Additional amount (65 or blind): 1,650 married; 2,050 unmarried.
Dependent: greater of 1,350 or earned income + 450.
SALT cap: 40,400 (MFJ), phased down above MAGI 505,000.
Child tax credit: 2,200 per qualifying child."""

PRIOR = """2025 Form 1040, Carters, MFJ. Line 1a wages 301,510. Line 2b interest 1,240.
Line 3b dividends 2,860. Line 7 capital gain 7,109. Schedule E duplex 0 (suspended loss).
Line 11 AGI 312,719. Itemized: no (standard 31,500). Line 19 CTC/ODC 4,900.
Withholding line 25a 44,761. Owed 1,388."""

FACTS = """Filing status: MFJ (2025 return; no change reported). Source: prior-year return.
Dependents: Ava and Leo under 17; Noah, age 18 (ODC). Source: client profile, birth dates.
W-2 Emily, employer Corwin Pharmaceuticals, wages 98,400, withholding 9,320. Source: portal W-2, 21 Jan.
W-2 Emily, employer Brightline: upload failed 22 Jan; not received. Source: portal error log.
1099-INT Bank of Fishers, interest 310. Source: portal, 20 Jan.
Rental: Noblesville duplex, 12 months rented. Source: client message, 19 Jan."""

AUTHORITY = [
    ("Section 63(c), standard deduction, as amended for 2026", 70,
     "63(c)(2) basic amounts; 63(c)(7) as amended by OBBBA;  Rev. Proc. 2025-32 sets the 2026 amounts."),
    ("Section 24, child tax credit, 2026", 70,
     "24(h) as amended: 2,200 per qualifying child for 2026; refundable portion 1,700."),
    ("Section 164(b)(6), SALT limit 2026", 60,
     "164(b)(7) as amended: 40,400 for 2026; reduced above the MAGI threshold, not below 10,000."),
    ("Section 469(i), rental real estate allowance", 40,
     "25,000 allowance for active participation, phased out between MAGI 100,000 and 150,000."),
    ("Section 1211(b), capital loss limit", 10,
     "Net capital loss deduction limited to 3,000 (1,500 MFS); carryover under 1212(b)."),
    ("Section 121, sale of principal residence", 5,
     "Exclusion up to 250,000 (500,000 MFJ) if ownership and use tests met."),
]

DOCS = [
    ("Portal message from Emily, 22 Jan", "Uploaded my Brightline W-2 just now. Let me know if you need anything else!"),
    ("Portal error log, 22 Jan", "Upload by Emily Carter at 19:42 failed: file exceeded 25 MB. No document stored."),
]


def build(budget: int):
    mem = ClientMemory()
    mem.remember(Memory("carters", 2024, "fact", "Brokerage account at Northline Securities, 1099-B expected.",
                        "call notes 2025-02-10", date(2025, 2, 10)))
    mem.remember(Memory("carters", None, "profile", "Northline account closed in 2024; no 1099-B from 2025 on.",
                        "client email 2026-02-03", date(2026, 2, 3)))
    mem.remember(Memory("carters", None, "preference", "Emily prefers email to phone; evenings only.",
                        "intake form 2022", date(2022, 3, 1)))
    mem.remember(Memory("carters", 2026, "open_question", "Ask whether the duplex had any repairs above 2,500.",
                        "Rebecca, review note 2026-06-12", date(2026, 6, 12), expires=date(2027, 4, 15)))
    recalled = mem.recall("carters", 2026, TODAY)
    secs = [
        rulebook.section(),
        Section("tax_year", "Tax-year rules 2026", TAX_YEAR_2026, required=True, priority=95, tax_year=2026,
                source="Levy pack us-federal-2026 v1.0"),
        Section("client_profile", "Client profile: the Carters", "Emily and James Carter, Carmel, Indiana "
                "(Hamilton County). Three children. Client since 2015.", required=True, priority=90,
                source="Ashgrove client file", client_id="carters"),
        Section("prior_year", "Prior-year return 2025", PRIOR, priority=80, tax_year=2025,
                source="Ashgrove e-file copy, accepted 2026-04-09", client_id="carters"),
        Section("facts", "Facts for 2026", FACTS, required=True, priority=85, tax_year=2026,
                source="Levy fact store", client_id="carters"),
        Section("task", "Task", "Draft the list of what is still missing for the Carters' 2026 return. "
                "For each item give the source that shows it is missing.", required=True, priority=100,
                tax_year=2026),
    ]
    for title, pri, text in AUTHORITY:
        secs.append(Section("authority", title, text, priority=pri, tax_year=2026,
                            source="Ashgrove corpus, as of 2027-01-15"))
    for title, text in DOCS:
        wrapped, _ = spotlight(text, "datamark")
        secs.append(Section("documents", title, wrapped, trust="untrusted", priority=75, client_id="carters",
                            source="client portal"))
    for m in recalled:
        secs.append(Section("memory", f"Memory: {m.kind} ({m.recorded})", m.text, priority=65,
                            tax_year=m.tax_year if m.kind == "fact" else 2026, source=m.source,
                            client_id="carters"))
    return assemble("carters", 2026, secs, budget), recalled, secs


def main():
    out = {}
    for budget in (2000, 900, 700, 400):
        try:
            p, recalled, secs = build(budget)
            out[budget] = dict(tokens=p.tokens, by_kind=p.by_kind(), dropped=p.dropped, stale=stale(p))
        except BudgetError as e:
            out[budget] = dict(error=str(e))
    p, recalled, secs = build(2000)
    out["recalled"] = [m.text for m in recalled]
    out["available_tokens"] = sum(s.tokens for s in secs)
    out["scan"] = {t: scan(x) for t, x in DOCS}
    (HERE / "carters_packet.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))
    (HERE / "carters_packet.txt").write_text(p.render())
    log = packet_log(p, "v3", "grok-4.20-0309-non-reasoning@xai", stale(p), [])
    (HERE / "carters_packet_log.json").write_text(json.dumps(log, indent=1))
    print("sha256", log["sha256"][:12])


if __name__ == "__main__":
    main()
