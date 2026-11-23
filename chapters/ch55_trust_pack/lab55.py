"""Lab 55: derive each vendor's data classes, re-review, and assemble
three clients' trust packs.

Part 1. A vendor's data classes were declared by hand in vendors.py.
Here they are derived instead: each system's vendors (USES_VENDOR) and
the clients each system touches give the data each vendor receives.
A vendor receiving data of an EU or UK resident gets "gdpr"; any
client data gives "customer"; return data gives "return_info". The
review is re-run with the union of declared and derived classes; a
declared class the derivation doesn't find is reported for a person
to check (the email gateway, which no inventory system names).

Part 2. A trust pack's contents for three clients: the Carters (joint
1040, Indiana, Pune and model), Lakeview Bakery (1120S, no Pune) and
an EU-resident client (1040, Germany, model only). Each pack lists the
letter clauses, the separate consents, the privacy notice, the AI
disclosure and the vendor list for the systems used, and is checked
for every vendor on the list being approved or conditional.
Run: python3 -m chapters.ch55_trust_pack.lab55
"""
import json
from dataclasses import replace
from pathlib import Path

from chapters.ch55_trust_pack.clients import clients
from chapters.ch55_trust_pack.vendors import VENDORS
from levy.trust.letter import EU, Client, clauses, consents
from levy.trust.vendor import decision, review

HERE = Path(__file__).parent
USES_VENDOR = {"S01": {"V4", "V1", "V2"}, "S02": {"V1", "V2"},
               "S03": {"V1", "V3", "V2"}, "S04": {"V1", "V2"},
               "S05": {"V2"}, "S09": {"V2"}, "S11": {"V6"}}
RETURN_SYSTEMS = {"S01", "S02", "S03", "S05"}


def derive(cs):
    cls = {v.key: set() for v in VENDORS}
    for c in cs:
        for s in c.systems:
            for v in USES_VENDOR.get(s, ()):
                cls[v].add("customer")
                if s in RETURN_SYSTEMS:
                    cls[v].add("return_info")
                if c.residence in EU or c.residence == "GB":
                    cls[v].add("gdpr")
        if c.pune:
            cls["V8"] |= {"customer", "return_info"}
            if c.residence in EU or c.residence == "GB":
                cls["V8"].add("gdpr")
    return cls


def pack(c: Client, decisions):
    vendors = sorted({v for s in c.systems
                      for v in USES_VENDOR.get(s, ())}
                     | ({"V8"} if c.pune else set()))
    blocked = [v for v in vendors if decisions[v] == "hold"]
    return {"client": c.key, "clauses": [k.key for k in clauses(c)],
            "consents": consents(c), "vendors": vendors,
            "blocked_by": blocked, "ready": not blocked}


def main():
    cs = clients()
    der = derive(cs)
    rows, decisions = [], {}
    for v in VENDORS:
        # never drop a declared class; report it for a person to check
        v2 = replace(v, classes=der[v.key] | v.classes)
        f = review(v2)
        decisions[v.key] = decision(f)
        rows.append({"key": v.key, "declared": sorted(v.classes),
                     "derived": sorted(v2.classes),
                     "added": sorted(v2.classes - v.classes),
                     "declared_not_derived": sorted(
                         (v.classes - der[v.key])
                         & {"customer", "gdpr", "return_info"}),
                     "before": decision(review(v)),
                     "after": decisions[v.key],
                     "new_findings": len(f) - len(review(v))})
    trio = [Client("Carters", "1040", True, "US-IN", True,
                   frozenset({"S01", "S02", "S03", "S05"}), True),
            Client("Lakeview", "1120S", False, "US-IN", False,
                   frozenset({"S01", "S02", "S05", "S09"}), True),
            Client("Keller", "1040", False, "DE", False,
                   frozenset({"S01", "S02", "S03", "S05"}), True)]
    packs = [pack(c, decisions) for c in trio]
    ready = sum(1 for c in cs if pack(c, decisions)["ready"])
    fixed = dict(decisions, V4="approve")
    ready_v4 = sum(1 for c in cs if pack(c, fixed)["ready"])
    fixed2 = dict(decisions, V4="approve", V2="approve")
    ready_v24 = sum(1 for c in cs if pack(c, fixed2)["ready"])
    no_s01 = sum(1 for c in cs if "V4" in {
        v for s in c.systems for v in USES_VENDOR.get(s, ())})
    out = {"vendors": rows, "packs": packs, "clients_ready": ready,
           "clients_ready_if_v4_fixed": ready_v4,
           "clients_ready_if_v2_v4_fixed": ready_v24,
           "clients_using_v4": no_s01, "clients": len(cs)}
    (HERE / "lab55_results.json").write_text(json.dumps(out, indent=1))
    for r in rows:
        print(r)
    for p in packs:
        print(p)
    print("ready", ready, "if V4 fixed", ready_v4, "V2+V4", ready_v24,
          "of", len(cs))


if __name__ == "__main__":
    main()
