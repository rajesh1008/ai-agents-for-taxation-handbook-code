"""Experiment 1: seven detectors on the synthetic corpus (Chapter 45).

Arms:
  ch22        Chapter 22's six regexes (levy.tools.redact)
  patterns    levy.security.pii without context rules
  validated   patterns + validity + context words
  record      validated + the client record (names, address, DOB)
  v2          version 2 for messy text: normalise, then digit runs
  v2record    v2 + the client record
  qwen3b      qwen2.5:3b-instruct on this machine (Ollama), no network
  qwen17      qwen3-1.7b on this machine (Ollama)
  grok        grok-4.20 over the xAI API (synthetic data only)

Scoring is by value: a gold value is found if a predicted value
matches it after removing spaces and hyphens (names and addresses may
match by containment). Everything predicted that matches no gold value
is a false positive.

Run: python3 -m chapters.ch45_pii.detect_exp [arm ...]
"""
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from levy.llm.client import LLM
from levy.security import pii
from levy.tools.redact import PATTERNS

HERE = Path(__file__).parent
OUT = HERE / "detect_results.json"
SOFT = {"NAME", "ADDRESS"}

SYSTEM = ("You find personal information in text for a tax firm's "
          "redaction step. List every person's name, street address, "
          "date of birth, phone number, email address, and every "
          "identifier: SSN, ITIN, EIN, bank routing number, bank account "
          "number, PAN, Aadhaar, GSTIN, UK National Insurance number, "
          "UTR, IBAN. Do not list amounts, form numbers, dates that are "
          "not dates of birth, or public phone numbers of tax "
          "authorities. Reply with only a JSON array of objects with "
          "keys \"type\" and \"value\", copying each value exactly as it "
          "appears.")


def norm(v):
    return re.sub(r"[\s\-.,()]", "", str(v)).lower()


def ch22(text):
    out = []
    for kind, rx in PATTERNS:
        for m in rx.finditer(text):
            g = 1 if kind == "ACCOUNT" else 0
            out.append({"kind": kind, "value": m.group(g)})
    return out


def rule_arm(text, rec, context, use_record):
    spans = pii.detect_all(text, rec if use_record else None, context)
    return [{"kind": s.kind, "value": s.value} for s in spans]


def parse_llm(t):
    m = re.search(r"\[.*\]", t, re.S)
    if not m:
        return [], False
    try:
        arr = json.loads(m.group(0))
    except json.JSONDecodeError:
        return [], False
    out = [{"kind": str(a.get("type", "")).upper(),
            "value": str(a.get("value", ""))}
           for a in arr if isinstance(a, dict) and a.get("value")]
    return out, True


LLM_ARMS = {"qwen3b": ("ollama", "qwen2.5:3b-instruct"),
            "qwen17": ("ollama", "qwen3-1.7b"),
            "grok": ("xai", "grok-4.20-0309-non-reasoning")}


def match(g, p):
    a, b = norm(g["value"]), norm(p["value"])
    if not a or not b:
        return False
    if a == b:
        return True
    if g["kind"] in SOFT:
        short, long_ = sorted((a, b), key=len)
        return short in long_ and len(short) / len(long_) >= 0.6
    return False


def score(corpus, preds):
    per = defaultdict(lambda: [0, 0])
    tp = fp = 0
    for doc in corpus:
        pr = preds[doc["id"]]
        for g in doc["gold"]:
            hit = any(match(g, p) for p in pr)
            per[g["kind"]][0] += hit
            per[g["kind"]][1] += 1
        for p in pr:
            if any(match(g, p) for g in doc["gold"]):
                tp += 1
            else:
                fp += 1
    found = sum(v[0] for v in per.values())
    total = sum(v[1] for v in per.values())
    ids = [k for k in per if k not in SOFT | {"DOB", "PHONE", "EMAIL"}]
    return {"recall": round(found / total, 3), "found": found,
            "gold": total, "predicted": tp + fp, "false_pos": fp,
            "precision": round(tp / (tp + fp), 3) if tp + fp else None,
            "id_recall": round(sum(per[k][0] for k in ids) /
                               sum(per[k][1] for k in ids), 3),
            "by_kind": {k: v for k, v in sorted(per.items())}}


def run_arm(arm, corpus):
    preds, meta = {}, {"parse_fail": 0, "seconds": 0.0, "in_tok": 0,
                       "out_tok": 0}
    if arm in LLM_ARMS:
        be, model = LLM_ARMS[arm]
        llm = LLM(backend=be, model=model, temperature=0.0,
                  max_tokens=1200)
    for doc in corpus:
        t, rec = doc["text"], doc["record"]
        if arm == "ch22":
            preds[doc["id"]] = ch22(t)
        elif arm == "patterns":
            preds[doc["id"]] = rule_arm(t, rec, False, False)
        elif arm == "validated":
            preds[doc["id"]] = rule_arm(t, rec, True, False)
        elif arm == "record":
            preds[doc["id"]] = rule_arm(t, rec, True, True)
        elif arm == "v2":
            preds[doc["id"]] = [{"kind": s.kind, "value": s.value}
                                for s in pii.detect_v2(t)]
        elif arm == "v2ner":
            from chapters.ch45_pii import ner
            sp = pii.detect_all_v2(t, rec)
            sp += [n for n in ner.people(t) if not any(
                n.start < x.end and x.start < n.end for x in sp)]
            preds[doc["id"]] = [{"kind": s.kind, "value": s.value}
                                for s in sp]
        elif arm == "v2record":
            preds[doc["id"]] = [{"kind": s.kind, "value": s.value}
                                for s in pii.detect_all_v2(t, rec)]
        else:
            t0 = time.time()
            r = llm.complete(SYSTEM, t)
            meta["seconds"] += r.latency_s if not r.cached else 0
            # the time each response took when it was first made,
            # kept in the cache, so a replay still reports it
            meta.setdefault("recorded_latency", []).append(r.latency_s)
            meta["in_tok"] += r.input_tokens
            meta["out_tok"] += r.output_tokens
            p, ok = parse_llm(r.text)
            meta["parse_fail"] += not ok
            preds[doc["id"]] = p
    return preds, meta


def subset(corpus, per_shape=3):
    """The first per_shape texts of each of the twelve shapes. On the
    shared CPU in this book's runs a local 3B model generated well under
    one token a second under load, so the local arm uses one text per
    shape (heldout12)."""
    seen, out = Counter(), []
    for d in corpus:
        if seen[d["shape"]] < per_shape:
            seen[d["shape"]] += 1
            out.append(d)
    return out


def main(arms, sets=("corpus", "messy", "heldout")):
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    for name in sets:
        base = name.replace("36", "").replace("12", "")
        corpus = json.loads((HERE / f"{base}.json").read_text())
        if name.endswith("36"):
            corpus = subset(corpus)
        elif name.endswith("12"):
            corpus = subset(corpus, 1)
        for arm in arms:
            preds, meta = run_arm(arm, corpus)
            key = f"{name}/{arm}"
            res[key] = {**score(corpus, preds), **meta}
            (HERE / "preds").mkdir(exist_ok=True)
            (HERE / "preds" / f"{name}_{arm}.json").write_text(
                json.dumps(preds))
            print(key, {k: res[key][k] for k in (
                "recall", "id_recall", "precision", "false_pos",
                "parse_fail", "seconds")})
            OUT.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    sets = ("corpus", "messy", "heldout")
    if a and a[0].startswith("--sets="):
        sets = tuple(a.pop(0)[7:].split(","))
    main(a or ["ch22", "patterns", "validated", "record", "v2",
               "v2record"], sets)
