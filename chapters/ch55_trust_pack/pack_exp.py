"""Experiment 3 (Chapter 55): the evidence pack for the Carters' 2027
return, and five ways to break it.

Writes ten small artefacts (stand-ins for the real files, with the
fields an auditor reads) into pack/carters_2027/, builds the chained
manifest, verifies it, then applies five failures, each to a fresh
copy: an edited computation; a missing model log; an 8879 recorded
before the review sign-off; an item removed with the chain rebuilt;
and the same rebuild checked against the head link sent to the client
in the filing confirmation (the anchor).
Run: python3 -m chapters.ch55_trust_pack.pack_exp
"""
import json
import shutil
from pathlib import Path

from levy.trust.pack import Item, manifest, verify

HERE = Path(__file__).parent
DIR = HERE / "pack" / "carters_2027"
ART = [
    ("engagement_letter", "letter.json", "2028-01-29T10:02:00-05:00",
     {"client": "Carter", "variant": "signatures", "signed_by": 2}),
    ("consents", "consents.json", "2028-01-29T10:05:00-05:00",
     {"docs": 4, "year_named": 2027, "signers": 2}),
    ("ai_disclosure", "ai_disclosure.json", "2028-01-29T10:05:30-05:00",
     {"systems": ["S01", "S02", "S03", "S05"], "version": "2028.1"}),
    ("source_documents", "sources.json", "2028-02-20T18:40:00-05:00",
     {"documents": 23, "sha256_listed": True}),
    ("computation", "computation.json", "2028-03-14T11:12:00-04:00",
     {"engine": "levy 2028.3", "lines": 214, "trace": "trace.jsonl"}),
    ("verifier_report", "verifier.json", "2028-03-14T11:13:00-04:00",
     {"checks": 412, "failed": 0, "citations_resolved": 31}),
    ("model_log", "model_log.json", "2028-03-14T11:14:00-04:00",
     {"calls": 57, "prompts_hashed": True, "redacted": True}),
    ("review_signoff", "signoff.json", "2028-03-16T15:30:00-04:00",
     {"reviewer": "Martin Reyes", "findings_open": 0}),
    ("form_8879", "f8879.json", "2028-03-18T09:20:00-04:00",
     {"signed_by": 2, "pin": "self-select"}),
    ("efile_ack", "ack.json", "2028-03-18T21:02:00-04:00",
     {"status": "accepted"}),
]


def build(d):
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    items = []
    for kind, name, t, body in ART:
        p = d / name
        p.write_text(json.dumps(body, indent=1, sort_keys=True))
        items.append(Item(kind, p, t))
    return items


def main():
    items = build(DIR)
    man = manifest(items)
    (DIR / "manifest.json").write_text(json.dumps(man, indent=1))
    anchor = man[-1]["link"]
    res = {"items": len(items), "clean": verify(items, man),
           "anchor": anchor[:16]}
    scratch = HERE / "pack" / "scratch"
    # 1 edited computation
    it = build(scratch)
    m = manifest(it)
    p = scratch / "computation.json"
    p.write_text(p.read_text().replace("214", "213"))
    res["edited_computation"] = verify(it, m)
    # 2 missing model log
    it = [x for x in build(scratch) if x.kind != "model_log"]
    res["missing_model_log"] = verify(it, manifest(it))
    # 3 8879 before sign-off
    it = build(scratch)
    it[8] = Item("form_8879", it[8].path, "2028-03-15T09:20:00-04:00")
    res["8879_before_signoff"] = verify(it, manifest(it))
    # 4 removal with chain rebuilt (verifier report)
    it = [x for x in build(scratch) if x.kind != "verifier_report"]
    m4 = manifest(it)
    res["removed_rebuilt"] = verify(it, m4)
    # 5 the same, against the anchor; a variant that removes nothing
    # required: a second, later model log is dropped
    res["removed_rebuilt_anchor_ok"] = m4[-1]["link"] == anchor
    it = build(scratch)
    extra = scratch / "model_log_2.json"
    extra.write_text(json.dumps({"calls": 3, "note": "amended"}))
    full = it[:7] + [Item("model_log", extra,
                          "2028-03-16T10:00:00-04:00")] + it[7:]
    mf = manifest(full)
    anchor2 = mf[-1]["link"]
    dropped = [x for x in full if x.path.name != "model_log_2.json"]
    md = manifest(dropped)
    res["quiet_drop_verify"] = verify(dropped, md)
    res["quiet_drop_anchor_ok"] = md[-1]["link"] == anchor2
    shutil.rmtree(scratch)
    (HERE / "pack_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
