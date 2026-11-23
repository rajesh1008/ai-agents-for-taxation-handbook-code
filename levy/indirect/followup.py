"""Supplier follow-ups for GSTR-2B differences: a template, and a
check for any draft (template or model) before a person sends it.

The check: every number-like token in the draft must come from the
facts given (amounts in Indian or plain digit grouping, invoice
numbers, GSTINs, dates); the draft must name the invoice number and
the supplier's GSTIN and ask for the GSTR-1 correction; and it must
not cite a section or rule outside the allowed list.
"""
import re
from decimal import Decimal
from typing import Dict, List

ALLOWED_CITES = {"GSTR-1", "GSTR-2B", "GSTR-1A", "GSTR-3B", "IMS"}


def inr(x: Decimal) -> str:
    """Indian digit grouping: 13,60,000."""
    s = f"{int(x)}"
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


def template(f: Dict) -> str:
    if f["kind"] == "MISMATCH":
        body = (f"Your GSTR-1 shows invoice {f['number']} dated "
                f"{f['date']} with a taxable value of Rs "
                f"{inr(f['their_taxable'])} and IGST of Rs "
                f"{inr(f['their_tax'])}. Our invoice copy shows Rs "
                f"{inr(f['our_taxable'])} and Rs {inr(f['our_tax'])}. "
                "Please correct the invoice in your next GSTR-1 "
                "(or GSTR-1A for the same period) so that the "
                "full credit appears in our GSTR-2B.")
    else:
        body = (f"Invoice {f['number']} dated {f['date']} for Rs "
                f"{inr(f['our_taxable'])} plus tax of Rs "
                f"{inr(f['our_tax'])} does not appear in our "
                "GSTR-2B. Please report it in your GSTR-1 for the "
                "period.")
    return (f"To {f['supplier']} (GSTIN {f['gstin']}),\n\n{body}\n\n"
            "Regards,\nNorthbridge India accounts payable")


def allowed_tokens(f: Dict) -> set:
    toks = {f["number"], f["gstin"], f["date"], "1A", "2B", "3B"}
    y, m, d = f["date"].split("-")
    toks |= {y, f"{d}-{m}-{y}", f"{d}/{m}/{y}", f"{d}.{m}.{y}",
             f"{int(d)}/{int(m)}/{y}"}
    mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
           "Sep", "Oct", "Nov", "Dec"][int(m) - 1]
    toks |= {f"{d}-{mon}-{y}", f"{int(d)}-{mon}-{y}"}
    for k in ("our_taxable", "our_tax", "their_taxable",
              "their_tax", "difference"):
        if k in f and f[k] is not None:
            v = Decimal(f[k])
            toks |= {inr(v), f"{int(v):,}", str(int(v)),
                     f"{v:.2f}", f"{int(v):,}.00", inr(v) + ".00"}
    return toks


NUM = re.compile(r"[A-Za-z0-9][A-Za-z0-9/\-,.]*\d[A-Za-z0-9/\-,.]*")


def check(draft: str, f: Dict) -> List[str]:
    issues = []
    ok = allowed_tokens(f)
    for m in NUM.finditer(draft):
        tok = m.group(0).rstrip(".,")
        if tok in ok or tok in ALLOWED_CITES:
            continue
        if tok.isdigit() and len(tok) <= 2:
            continue                       # list numbering, "1A"
        issues.append(f"unsupported token {tok}")
    if f["number"] not in draft:
        issues.append("invoice number missing")
    if f["gstin"] not in draft:
        issues.append("GSTIN missing")
    if "GSTR-1" not in draft:
        issues.append("no request to correct GSTR-1")
    for cite in re.findall(r"\b(?:[Ss]ection|[Rr]ule|s\.)\s*\d+\w*",
                           draft):
        issues.append(f"citation not allowed: {cite}")
    return issues
