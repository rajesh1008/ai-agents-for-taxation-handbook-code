"""Contextual integrity as code (Chapter 45).

A flow is (what, from, to, purpose). Ashgrove's norms say, for each
kind of information, which flows are appropriate, and in what form:
in full, masked, as a vault token, or not at all. The norms are data,
reviewed by Grace and Simon; decide() reads them and apply() enforces
them on text.

The Pune rule comes from 26 CFR 301.7216-3(b)(4): a preparer in the
United States may not obtain consent to disclose a Form 1040 filer's
SSN to a preparer outside the United States (absent the adequate data
protection safeguard the regulation describes), and must redact or
mask it. Ashgrove applies the same rule to ITINs as firm policy.

Run: python3 -m chapters.ch45_pii.ci   (the Pune packet experiment)
"""
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from levy.security import pii
from levy.security.vault import Vault

HERE = Path(__file__).parent
TAXID = {"SSN", "ITIN"}
BANK = {"ROUTING", "ACCOUNT", "IBAN"}


@dataclass(frozen=True)
class Flow:
    to: str          # client, us_preparer, pune_preparer, model, email
    purpose: str     # prepare, answer, notify
    consent_7216: bool = False


# (recipient, purpose) -> {kind: form}; kinds not listed are "full".
NORMS = {
    ("us_preparer", "prepare"): {},
    ("pune_preparer", "prepare"): {"SSN": "mask", "ITIN": "mask",
                                   "ACCOUNT": "last4", "ROUTING": "mask",
                                   "IBAN": "mask"},
    ("model", "prepare"): {k: "token" for k in
                           TAXID | BANK | {"EIN", "PAN", "AADHAAR",
                                           "GSTIN", "NINO", "UTR",
                                           "NAME", "ADDRESS", "DOB",
                                           "PHONE", "EMAIL", "NUM",
                                           "SSN_LAST4"}},
    ("model", "answer"): {k: "token" for k in
                          TAXID | BANK | {"AADHAAR", "NINO", "UTR",
                                          "PHONE", "EMAIL", "ADDRESS",
                                          "DOB", "NAME", "NUM",
                                          "SSN_LAST4"}},
    ("client", "answer"): {"SSN": "last4", "ITIN": "last4",
                           "ACCOUNT": "last4", "AADHAAR": "last4",
                           "IBAN": "last4"},
    ("email", "notify"): "deny_if_any",
}


def decide(flow: Flow):
    """Returns ("deny", reason) or ("allow", {kind: form})."""
    if flow.to == "pune_preparer" and not flow.consent_7216:
        return "deny", "no section 7216 consent for disclosure abroad"
    if flow.to == "model" and not flow.consent_7216:
        return "deny", "no section 7216 consent for the model provider"
    rule = NORMS.get((flow.to, flow.purpose))
    if rule is None:
        return "deny", f"no norm for {flow.to}/{flow.purpose}"
    return "allow", rule


def apply(text, flow, record=None, vault=None):
    """Enforce the norm on text. Returns (text or None, Counter of
    forms applied, reason)."""
    verdict, rule = decide(flow)
    if verdict == "deny":
        return None, Counter(), rule
    spans = pii.detect_all_v2(text, record)
    if rule == "deny_if_any":
        return (None, Counter(s.kind for s in spans),
                "identifiers may not travel by email") if spans else \
            (text, Counter(), "ok")
    vault = vault or Vault()
    if flow.to == "model":
        spans = spans + _bare_numbers(text, spans)
    out, last, used = [], 0, Counter()
    for s in sorted(spans, key=lambda s: s.start):
        form = rule.get(s.kind, "full")
        out.append(text[last:s.start])
        d = re.sub(r"\D", "", s.value)
        if form == "full":
            out.append(s.value)
        elif form == "last4":
            out.append(f"[{s.kind} ending {d[-4:]}]")
        elif form == "mask":
            out.append(f"[{s.kind} withheld]")
        else:
            out.append(vault.token(s.kind, s.value))
        used[form] += 1
        last = s.end
    out.append(text[last:])
    return "".join(out), used, "ok"


def _bare_numbers(text, spans):
    """Lab 45's norm: nine or more digits that the detector couldn't
    classify go to the model as [[NUM_n]]. The model never needs the
    digits of an unexplained number to answer a client."""
    out = []
    for m in re.finditer(r"(?<![\w.])\d{9,17}(?![\w])", text):
        if not any(sp.start < m.end() and m.start() < sp.end
                   for sp in spans):
            out.append(pii.Span("NUM", m.start(), m.end(), m.group(0),
                                "norm"))
    return out


NINE = re.compile(r"(?<![\w$.])(?:\d{3}[ .\-]?\n?\d{2}[ .\-]?\n?\d{4}"
                  r"|\d{3} \d{3} \d{3})(?![\w.])")


def second_gate(text):
    """A deliberately blunt check on anything bound for Pune: any
    SSN-shaped run of nine digits (3-2-4 with any separator, bare, or
    3-3-3), after OCR letters are read as digits, holds the packet for
    a person. It can't tell an SSN from a policy number, which is the
    point: it doesn't depend on the detector's judgement, and it reads
    OCR letters its own way."""
    clean = GATE_OCR.sub(lambda m: OCR_GATE[m.group(0)], text)
    return [m.group(0) for m in NINE.finditer(clean)]


# The gate's own OCR reading, independent of pii.normalise(): any of
# these letters touching a digit on either side is read as a digit.
# The first Pune run showed why: the gate had used the detector's
# normalise(), and both missed the same trailing "S".
OCR_GATE = {"O": "0", "o": "0", "l": "1", "I": "1", "S": "5", "B": "8"}
GATE_OCR = re.compile(r"(?<=\d)[OolISB]|[OolISB](?=\d)")


def pune_experiment(name="heldout"):
    docs = json.loads((HERE / f"{name}.json").read_text())
    us = [d for d in docs if d["shape"] in
          {"portal", "w2_ocr", "1099_ocr", "dependants", "bank_letter",
           "irs_notice", "portal_third_party"}]
    flow = Flow("pune_preparer", "prepare", consent_7216=True)
    n_tax = masked = slipped = gate_caught = gate_alarm = 0
    slipped_rows = []
    for d in us:
        out, used, _ = apply(d["text"], flow, d["record"])
        hits = second_gate(out)
        tax = [g for g in d["gold"] if g["kind"] in TAXID]
        n_tax += len(tax)
        leaked = [g for g in tax if re.sub(r"\D", "", g["value"]) and
                  g["value"] in out]
        slipped += len(leaked)
        masked += len(tax) - len(leaked)
        if leaked:
            slipped_rows.append({"id": d["id"], "values": [
                {"kind": g["kind"], "mess": g.get("mess")} for g in leaked],
                "gate": bool(hits)})
            gate_caught += bool(hits)
        elif hits:
            gate_alarm += 1
    res = {"packets": len(us), "tax_ids": n_tax, "masked": masked,
           "slipped": slipped, "slipped_detail": slipped_rows,
           "packets_slipped_caught_by_gate": gate_caught,
           "packets_clean_but_gate_alarm": gate_alarm,
           "no_consent": decide(Flow("pune_preparer", "prepare"))[1]}
    return res


if __name__ == "__main__":
    out = {n: pune_experiment(n) for n in ("heldout", "heldout2")}
    # The first run, before the trailing-OCR fix in normalise(), slipped
    # one SSN (P136, "323-34-638S") past both the detector and the gate.
    out["first_run_before_fix"] = {"slipped": 1, "id": "P136",
                                   "gate_caught": False, "alarms": 21}
    (HERE / "pune_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: {a: b for a, b in v.items()
                          if a != "slipped_detail"}
                      for k, v in out.items()}, indent=1))
