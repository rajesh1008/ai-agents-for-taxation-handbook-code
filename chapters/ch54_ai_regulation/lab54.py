"""Lab 54: the obligations calendar and the evidence gaps.

Part 1 counts, for each date in inventory.DAYS, the EU AI Act
obligations and state duties that apply to the inventory, under
both Colorado readings. Part 2 checks the firm's AI register (the
evidence it held on 24 April 2028, as recorded by Simon Archer) for
each duty due that day and lists the gaps. The register is the
story's state, written down before the check was run.
Run: python3 -m chapters.ch54_ai_regulation.lab54
"""
import json
from dataclasses import replace
from datetime import date
from pathlib import Path

from chapters.ch54_ai_regulation.inventory import DAYS, SYSTEMS, USES
from levy.regulation.aiact import classify, high_risk
from levy.regulation.statelaw import duties

HERE = Path(__file__).parent
EVIDENCE_FOR = {
    "Art 4": "literacy training record",
    "Art 50(1)": "AI disclosure at first interaction",
    "Art 50(2)": "machine-readable marking of output",
    "Art 50(4)": "public disclosure on published text",
    "6-1-1704(1)-(2)": "pre-decision notice",
    "6-1-1704(3)": "adverse outcome letter template",
    "6-1-1705": "correction and human review procedure",
    "6-1-1703": "three-year decision records",
    "Utah Code 13-77": "spoken and written AI disclosure",
    "Art 6(4)": "documented Art 6(3) assessment",
    "Art 16": "provider conformity file",
    "Art 26(1)-(2)": "instructions and named overseer",
    "Art 26(5)-(6)": "monitoring and six-month logs",
    "Art 26(7)": "notice to workers and representatives",
    "Art 26(11)": "notice to affected people",
    "Art 86": "explanation procedure",
}
REGISTER = {
    "S01": {"literacy training record"},
    "S02": {"literacy training record"},
    "S03": {"literacy training record",
            "AI disclosure at first interaction",
            "spoken and written AI disclosure"},
    "S04": {"literacy training record",
            "spoken and written AI disclosure"},
    "S05": {"literacy training record"},
    "S06": {"pre-decision notice", "three-year decision records"},
    "S07": set(),
    "S08": {"three-year decision records"},
    "S09": {"literacy training record"},
    "S10": {"literacy training record"},
    "S11": {"literacy training record"},
    "S12": {"literacy training record"},
}


def due(day, broad, systems=None):
    out = {}
    for s in systems or SYSTEMS:
        r = classify(s)
        provs = [o.provision for o in r.due_by(day)]
        if s.annex_iii and r.in_scope and not high_risk(s)[0]:
            provs.append("Art 6(4)")
        provs += [d.section for d in duties(USES[s.key], day, broad)]
        out[s.key] = provs
    return out


def gaps_for(day, broad, systems=None):
    g = []
    for k, provs in due(day, broad, systems).items():
        for p in provs:
            ev = EVIDENCE_FOR[p]
            if ev not in REGISTER[k]:
                g.append([k, p, ev])
    return g


def inject():
    """Three failure injections from the chapter."""
    base = gaps_for(DAYS[-1], False)
    hamburg = [replace(s, output_in_eu=True) if s.key == "S07" else s
               for s in SYSTEMS]
    ordering = [replace(s, derogation=None) if s.key == "S12" else s
                for s in SYSTEMS]
    g1 = gaps_for(DAYS[-1], False, hamburg)
    g2 = gaps_for(DAYS[-1], False, ordering)
    june = date(2027, 6, 30)
    ut = [p for v in due(june, False).values() for p in v
          if p.startswith("Utah")]
    return {"base": len(base),
            "hamburg_reviewers": {"gaps": len(g1), "new": [
                r for r in g1 if r not in base]},
            "scheduler_orders": {"gaps": len(g2), "new": [
                r for r in g2 if r not in base], "gone": [
                r for r in base if r not in g2]},
            "june_2027_utah": {"duties": len(ut), "gaps": len([
                r for r in gaps_for(june, False)
                if r[1].startswith("Utah")])}}


def main():
    cal = []
    for d in DAYS:
        n = due(d, False)
        b = due(d, True)
        cal.append({"day": d.isoformat(),
                    "eu": sum(len([p for p in v if p.startswith("Art")])
                              for v in n.values()),
                    "state_narrow": sum(len([p for p in v
                                             if not p.startswith("Art")])
                                        for v in n.values()),
                    "state_broad": sum(len([p for p in v
                                            if not p.startswith("Art")])
                                       for v in b.values())})
    day = DAYS[-1]
    gaps = {}
    for reading, broad in (("narrow", False), ("broad", True)):
        g = []
        for k, provs in due(day, broad).items():
            for p in provs:
                ev = EVIDENCE_FOR[p]
                if ev not in REGISTER[k]:
                    g.append([k, p, ev])
        gaps[reading] = g
    out = {"calendar": cal, "gaps": gaps,
           "gap_counts": {k: len(v) for k, v in gaps.items()},
           "injections": inject()}
    (HERE / "lab54_results.json").write_text(json.dumps(out, indent=1))
    for c in cal:
        print(c)
    for k, v in gaps.items():
        print(k, len(v))
        for row in v:
            print("  ", row)
    print(json.dumps(out["injections"], indent=1))


if __name__ == "__main__":
    main()
