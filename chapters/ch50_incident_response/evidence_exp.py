"""Section 50.4: an evidence log for the drill, and four ways to
tamper with it.
Run: python3 -m chapters.ch50_incident_response.evidence_exp
"""
import copy
import json
from pathlib import Path

from levy.incident.evidence import EvidenceLog

HERE = Path(__file__).parent
TIMELINE = [
    ("2028-03-04T01:12:27+05:30", "gateway", "alert",
     {"signals": ["new_host", "unusual_hour"], "principal": "bk_agent"}),
    ("2028-03-03T14:50:00-05:00", "simon", "acknowledged", {}),
    ("2028-03-03T14:58:00-05:00", "rohan", "token_revoked",
     {"principal": "bk_agent"}),
    ("2028-03-03T15:20:00-05:00", "owen", "logs_exported",
     {"rows": 412, "sha256": "recorded at export"}),
    ("2028-03-03T16:05:00-05:00", "martin", "irs_liaison_called", {}),
    ("2028-03-03T16:30:00-05:00", "simon", "scope_estimate",
     {"clients": 412, "with_ssn_or_account": 166}),
]


def build():
    log = EvidenceLog()
    for at, actor, kind, detail in TIMELINE:
        log.append(at, actor, kind, detail)
    return log


def main():
    log = build()
    anchor = log.head
    res = {"records": len(log.records), "clean": log.verify(anchor)}
    t = copy.deepcopy(log)
    t.records[5]["detail"]["clients"] = 212
    res["edit_record_5"] = t.verify(anchor)
    t = copy.deepcopy(log)
    del t.records[3]
    res["delete_record_3"] = t.verify(anchor)
    t = copy.deepcopy(log)
    t.records[1], t.records[2] = t.records[2], t.records[1]
    res["swap_1_2"] = t.verify(anchor)
    # rebuild the whole chain after the edit: consistent, but not the
    # anchored head
    t = EvidenceLog()
    for at, actor, kind, detail in TIMELINE:
        d = dict(detail)
        if kind == "scope_estimate":
            d["clients"] = 212
        t.append(at, actor, kind, d)
    res["rebuilt_without_anchor"] = t.verify()
    res["rebuilt_with_anchor"] = t.verify(anchor)
    (HERE / "evidence_results.json").write_text(json.dumps(res, indent=1))
    print(res)


if __name__ == "__main__":
    main()
