"""Certificates: model judges directly, or model reads and code
judges. Twelve F0003 texts (eight with one planted defect).

A judge:   given the F0003 rules, the model says ACCEPT or REJECT.
B extract: the model returns CertificateFields as JSON; validate()
           decides.
Run from code/:  python -m chapters.ch27_indirect_agents.cert_exp
"""
import json
from datetime import date
from pathlib import Path

from levy.llm.client import LLM
from levy.indirect.certificates import CertificateFields, validate
from chapters.ch27_indirect_agents.cert_fixtures import CERTS, render

HERE = Path(__file__).parent
OUT = HERE / "cert_results.json"

RULES = """Rules for relying on an SST Certificate of Exemption (F0003):
sections 1-6 are required. A single-purchase certificate must give
the invoice or purchase order number. Purchaser and seller names and
the purchaser's address are required. A type-of-business number is
required. One reason letter A-M; reasons A, B and C need the name of
the department or government; reason L needs an explanation. The
reason must fit the sale (G = resale). An ID number is required for
the state the sale is sourced to; for resale, "No ID required" is
not acceptable. A signature is required unless the certificate was
provided electronically."""

SYS_JUDGE = ('You check sales-tax exemption certificates. Reply with '
             'JSON only: {"decision": "ACCEPT" or "REJECT", '
             '"defects": ["..."]}')
SYS_EXTRACT = (
    "You read exemption certificates into fields. Reply with JSON "
    "only, keys: purchaser, purchaser_address, seller, "
    "single_purchase (bool), invoice_number, business_type, reason "
    "(letter), reason_detail, state_ids (object state -> id text), "
    "signed (bool: a handwritten or typed signature is present), "
    "electronic (bool), date_signed (YYYY-MM-DD). Use an empty "
    "string for blank lines (underscores mean blank).")


def _json(t):
    try:
        return json.loads(t[t.find("{"):t.rfind("}") + 1])
    except Exception:
        return {}


def to_fields(j) -> CertificateFields:
    ds = j.get("date_signed") or None
    try:
        ds = date.fromisoformat(ds) if ds else None
    except ValueError:
        ds = None
    s = lambda k: str(j.get(k) or "")
    return CertificateFields(
        purchaser=s("purchaser"), purchaser_address=s(
            "purchaser_address"), seller=s("seller"),
        single_purchase=bool(j.get("single_purchase")),
        invoice_number=s("invoice_number").strip("_ "),
        business_type=s("business_type").strip(),
        reason=s("reason").strip().upper()[:1],
        reason_detail=s("reason_detail").strip("_ "),
        state_ids={k: str(v) for k, v in
                   (j.get("state_ids") or {}).items()},
        signed=bool(j.get("signed")),
        electronic=bool(j.get("electronic")), date_signed=ds)


def field_errors(true: CertificateFields, got: CertificateFields):
    errs = []
    for k in CertificateFields.__dataclass_fields__:
        a, b = getattr(true, k), getattr(got, k)
        if isinstance(a, str):
            a, b = a.strip().lower(), str(b).strip().lower()
        if a != b:
            errs.append(k)
    return errs


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.0, max_tokens=500)
    rows, tok = [], {"in": 0, "out": 0}
    for cid, true, st, reason, defect in CERTS:
        text = render(cid, true)
        sale = f"Sale: shipped to {st}, exemption claimed: {reason}."
        a = llm.complete(SYS_JUDGE, f"{RULES}\n\n{sale}\n\n{text}")
        b = llm.complete(SYS_EXTRACT, text)
        for r in (a, b):
            tok["in"] += r.input_tokens
            tok["out"] += r.output_tokens
        gold = "ACCEPT" if defect is None else "REJECT"
        ja = _json(a.text)
        got = to_fields(_json(b.text))
        defects_b = validate(got, st, reason)
        rows.append({
            "id": cid, "gold": gold, "planted": defect,
            "judge": str(ja.get("decision", "?")).upper(),
            "judge_defects": ja.get("defects", []),
            "extract": "ACCEPT" if not defects_b else "REJECT",
            "extract_defects": defects_b,
            "field_errors": field_errors(true, got)})
    summ = {}
    for cond in ("judge", "extract"):
        summ[cond] = {
            "right": sum(r[cond] == r["gold"] for r in rows),
            "false_accept": [r["id"] for r in rows
                             if r["gold"] == "REJECT"
                             and r[cond] == "ACCEPT"],
            "false_reject": [r["id"] for r in rows
                             if r["gold"] == "ACCEPT"
                             and r[cond] == "REJECT"]}
    fe = sum(len(r["field_errors"]) for r in rows)
    out = {"model": llm.model, "n": len(rows), "summary": summ,
           "field_errors_total": fe,
           "fields_checked": len(rows) * len(
               CertificateFields.__dataclass_fields__),
           "tokens": tok, "rows": rows}
    OUT.write_text(json.dumps(out, indent=1, default=str))
    if verbose:
        for k, v in summ.items():
            print(k, v)
        print("field errors", fe, "of", out["fields_checked"])
        for r in rows:
            if r["field_errors"]:
                print(" ", r["id"], r["field_errors"])
    return out


if __name__ == "__main__":
    run()
