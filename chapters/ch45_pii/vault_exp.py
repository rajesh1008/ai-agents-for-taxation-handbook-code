"""Experiment 2: redact, call, restore (Chapter 45).

Two tasks on the held-out messy texts, each run three ways with
grok-4.20 at temperature 0:
  raw   the text goes to the model as written
  v1    Vault over the version 1 detector plus the client record
  v2    Vault over the version 2 detector plus the client record

Reply task (portal, third-party, Indian and UK messages, 52 texts):
draft a short reply to the client. Extraction task (W-2 and 1099 OCR,
27 texts): return JSON with the recipient's name and TIN, the payer's
or employer's EIN and the account number if any.

Measured, all by code:
  leaks     gold values (any kind) present in the request we sent
  utility   reply: restored text names the client and has no unknown
            token; extraction: restored fields equal the gold values
  unknown   tokens in the reply the vault never issued (fail closed)
  exposed   full identifiers (SSN, ITIN, account, Aadhaar...) in the
            client-facing reply after restore with masking

Run: python3 -m chapters.ch45_pii.vault_exp
"""
import json
import re
from collections import Counter
from pathlib import Path

from levy.llm.client import LLM
from levy.security import pii
from levy.security.vault import Vault, UnknownToken, TOKEN

HERE = Path(__file__).parent
OUT = HERE / "vault_results.json"
REPLY_SHAPES = {"portal", "portal_third_party", "in_message", "uk_letter"}
EXTRACT_SHAPES = {"w2_ocr", "1099_ocr"}
FULL_IDS = {"SSN", "ITIN", "ACCOUNT", "AADHAAR", "NINO", "IBAN", "UTR",
            "PAN"}

REPLY_BASE = ("You draft replies for Ashgrove Tax & Advisory's client "
              "portal. Write a reply of two or three sentences to the "
              "client message below: greet the client by name, "
              "acknowledge what they sent or asked, and say a preparer "
              "will confirm. Never repeat an identification number or a "
              "full account number.")
PLACEHOLDERS = (" Text in double square brackets, like [[NAME_1]], is a "
                "placeholder: copy it exactly as written when you need it.")
REPLY_SYS = REPLY_BASE + PLACEHOLDERS
# The first raw run used REPLY_SYS, and in 9 of 53 replies the model
# wrote its own "[[CLIENT_NAME]]" although nothing was redacted. The
# raw arm now gets the prompt without the placeholder sentence.
EXTRACT_SYS = ("Extract fields from this tax form text. Reply with only "
               "JSON: {\"recipient_name\": ..., \"recipient_tin\": ..., "
               "\"payer_ein\": ..., \"account\": ...}, using null when a "
               "field is absent. Copy values exactly as written. Text in "
               "double square brackets, like [[SSN_1]], is a placeholder: "
               "copy it exactly.")


def norm(v):
    return re.sub(r"[\s\-.,()]", "", str(v)).lower()


def leaks(sent, gold):
    s = norm(sent)
    return [g["kind"] for g in gold if len(norm(g["value"])) >= 4
            and norm(g["value"]) in s]


def make_vault(doc, arm):
    v = Vault()
    rec = doc["record"]
    if arm == "v1":
        spans = pii.detect_all(doc["text"], rec)
    else:
        spans = pii.detect_all_v2(doc["text"], rec)
    return v, v.redact(doc["text"], spans)


def run(llm, docs, arm, task):
    rows = []
    for d in docs:
        if arm == "raw":
            v, text = None, d["text"]
        else:
            v, text = make_vault(d, arm)
        if task == "reply":
            system = REPLY_BASE if arm == "raw" else REPLY_SYS
        else:
            system = EXTRACT_SYS
        r = llm.complete(system, text)
        row = {"id": d["id"], "shape": d["shape"],
               "leaks": leaks(system + text, d["gold"]),
               "in": r.input_tokens, "out": r.output_tokens,
               "tokens_sent": len(TOKEN.findall(text))}
        out = r.text
        try:
            if v is not None and task == "reply":
                out = v.restore(out, mask=FULL_IDS)
            elif v is not None:
                out = restore_fields(out, v)
            row["unknown"] = False
        except UnknownToken as e:
            row["unknown"], out = str(e), ""
        row["broken"] = len(re.findall(r"\[\[?[A-Z]+_\d+\]?\]?", out))
        if task == "reply":
            names = d["record"]["NAME"]
            row["named"] = any(n.lower() in out.lower() for n in names)
            row["exposed"] = [g["kind"] for g in d["gold"]
                              if g["kind"] in FULL_IDS and
                              len(norm(g["value"])) >= 6 and
                              norm(g["value"]) in norm(out)]
            row["ok"] = bool(out) and row["named"] and not row["exposed"] \
                and not row["broken"]
        else:
            row.update(score_extract(out, d))
        row["reply"] = out[:400]
        rows.append(row)
    return rows


def restore_fields(out, v):
    """Parse the model's JSON first, then restore each value. Restoring
    into the serialised text breaks the JSON whenever a value holds a
    line break or a quote; the first run lost 7 of 28 forms that way."""
    m = re.search(r"\{.*\}", out, re.S)
    try:
        f = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return out
    return json.dumps({k: v.restore(x) if isinstance(x, str) else x
                       for k, x in f.items()})


def score_extract(out, d):
    m = re.search(r"\{.*\}", out, re.S)
    try:
        f = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        f = {}
    gold = {g["kind"]: g["value"] for g in d["gold"]}
    want = {"recipient_name": gold.get("NAME"),
            "recipient_tin": gold.get("SSN") or gold.get("ITIN"),
            "payer_ein": gold.get("EIN"), "account": gold.get("ACCOUNT")}
    right = {k: (norm(f.get(k)) == norm(w)) if w else not f.get(k)
             for k, w in want.items()}
    return {"fields_right": sum(right.values()), "fields": len(right),
            "ok": all(right.values()), "wrong": [k for k, x in right.items()
                                                  if not x]}


def summary(rows, task):
    n = len(rows)
    s = {"n": n, "ok": sum(r["ok"] for r in rows),
         "with_leak": sum(bool(r["leaks"]) for r in rows),
         "leaked_values": sum(len(r["leaks"]) for r in rows),
         "leak_kinds": dict(Counter(k for r in rows for k in r["leaks"])),
         "unknown": sum(bool(r["unknown"]) for r in rows),
         "broken": sum(bool(r["broken"]) for r in rows),
         "in_tok": sum(r["in"] for r in rows),
         "out_tok": sum(r["out"] for r in rows)}
    if task == "reply":
        s["exposed"] = sum(bool(r["exposed"]) for r in rows)
        s["named"] = sum(r["named"] for r in rows)
    else:
        s["fields_right"] = sum(r["fields_right"] for r in rows)
        s["fields"] = sum(r["fields"] for r in rows)
    return s


def main():
    docs = json.loads((HERE / "heldout.json").read_text())
    llm = LLM(backend="xai", model="grok-4.20-0309-non-reasoning",
              temperature=0.0, max_tokens=500)
    res, detail = {}, {}
    for task, shapes in (("reply", REPLY_SHAPES),
                         ("extract", EXTRACT_SHAPES)):
        ds = [d for d in docs if d["shape"] in shapes]
        for arm in ("raw", "v1", "v2"):
            rows = run(llm, ds, arm, task)
            res[f"{task}/{arm}"] = summary(rows, task)
            detail[f"{task}/{arm}"] = rows
            print(task, arm, res[f"{task}/{arm}"])
    OUT.write_text(json.dumps({"summary": res, "rows": detail}, indent=1))


if __name__ == "__main__":
    main()
