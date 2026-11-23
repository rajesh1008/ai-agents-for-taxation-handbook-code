"""Experiment 3 (Chapter 52): an access review, population and sample.

Synthetic roster for the 2027 season and after: 46 Indianapolis
staff, 18 Pune staff, 12 seasonal preparers who left in April 2027,
3 other leavers. Grants on seven systems, plus one credential per
agent tool from Chapter 44's snapshot (19). Rates are planted to
resemble what small-firm access reviews commonly turn up: SSO
systems are revoked on the leaving day; the separately-managed tax
software and the Pune viewer are revoked by hand; the Pune viewer
used local accounts without MFA until October 2027; one agent's
owner left; two non-gateway credentials (a notices mailbox poller and
a shadow-log export job) have no QI-approved equivalent; one shared
front-desk login exists; one seasonal
preparer's tax-software login was never revoked. The review runs on the whole population,
then the same population is tested by an auditor-style random sample
of 25 grants, 10,000 times, to see how often a sample catches each
exception kind.
Run: python3 -m chapters.ch52_security_rules.access_exp
"""
import json
import random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from levy.compliance.access import Grant, Person, review

HERE = Path(__file__).parent
SNAP = HERE.parent / "ch44_threat_model" / "model_snapshot.json"
TODAY = date(2028, 3, 13)
SSO = ["email", "portal_admin", "documents", "client_file"]
MANUAL = ["pro_software"]
PUNE = ["pune_viewer"]


def build(seed=52):
    rng = random.Random(seed)
    people, grants = [], []
    for i in range(46):
        people.append(Person(f"IN{i:02d}"))
    for i in range(18):
        people.append(Person(f"PN{i:02d}"))
    for i in range(12):
        people.append(Person(f"SE{i:02d}",
                             date(2027, 4, rng.randint(16, 30))))
    leavers = [date(2027, 7, 9), date(2027, 9, 30), date(2027, 12, 17)]
    for i, d in enumerate(leavers):
        people.append(Person(f"LV{i}", d))
    for p in people:
        pune = p.id.startswith("PN")
        systems = (SSO + (PUNE if pune else MANUAL)
                   + (["gateway_console"] if p.id in
                      ("IN00", "IN01", "IN02") else []))
        for s in systems:
            rev = None
            if p.left_on:
                if s in SSO or s == "gateway_console":
                    rev = p.left_on
                elif p.id == "SE03":
                    rev = None            # never revoked
                elif rng.random() < 0.45:
                    rev = p.left_on + timedelta(rng.randint(3, 21))
                else:
                    rev = p.left_on
            mfa = not (s == "pune_viewer" and rng.random() < 0.3)
            grants.append(Grant(p.id, s, "human", rev, mfa=mfa))
    grants.append(Grant("frontdesk", "portal_admin", "human",
                        mfa=False))
    tools = json.loads(SNAP.read_text())["model"]["tools"]
    for t in tools:
        owner = "LV1" if t[0] == "bookkeeping" else "IN01"
        grants.append(Grant(f"{t[0]}.{t[1]}", "gateway", "agent",
                            owner=owner, qi_approved=True))
    grants.append(Grant("notices.mail_poller", "email", "agent",
                        owner="IN02"))
    grants.append(Grant("shadow_export", "shadow_log", "agent",
                        owner="IN01"))
    return people, grants


def sample_catch(grants, exc, n=25, trials=10000, seed=7):
    rng = random.Random(seed)
    keyed = Counter()
    hit_any = 0
    by_grant = {}
    for e in exc:
        by_grant.setdefault((e.principal, e.system), set()).add(e.kind)
    kinds = sorted({e.kind for e in exc})
    for _ in range(trials):
        pick = rng.sample(grants, n)
        seen = set()
        for g in pick:
            seen |= by_grant.get((g.principal, g.system), set())
        hit_any += bool(seen)
        for k in seen:
            keyed[k] += 1
    return {"any": hit_any / trials,
            "by_kind": {k: keyed[k] / trials for k in kinds}}


def main():
    people, grants = build()
    exc = review(people, grants, TODAY)
    kinds = Counter(e.kind for e in exc)
    late = [e.days for e in exc if e.kind == "revoked late"]
    still = [e.days for e in exc if e.kind == "leaver still active"]
    out = {"people": len(people), "grants": len(grants),
           "agent_grants": sum(g.kind == "agent" for g in grants),
           "exceptions": len(exc), "by_kind": dict(kinds),
           "grants_with_exception": len({(e.principal, e.system)
                                         for e in exc}),
           "late_days": sorted(late), "still_active_days": still,
           "sample25": sample_catch(grants, exc)}
    print(json.dumps(out, indent=1))
    (HERE / "access_results.json").write_text(
        json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
