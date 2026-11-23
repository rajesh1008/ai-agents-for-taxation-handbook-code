"""XBRL facts from public filings: the SEC's company-facts JSON and the
inline XBRL (iXBRL) inside a 10-K.

Two things trip up anyone who reads these naively, and both are handled
here:
- the company-facts API returns facts **without dimensions** only; a
  value tagged on an axis (income taxes paid in China, on
  IncomeTaxAuthorityAxis) is in the iXBRL and not in the API;
- iXBRL displays numbers scaled and unsigned: <ix:nonFraction scale="6"
  sign="-">0.3</ix:nonFraction> means -300,000.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class XFact:
    concept: str               # "us-gaap:IncomeTaxExpenseBenefit"
    value: Decimal
    unit: str
    start: str | None
    end: str
    dims: tuple = ()           # (("us-gaap:IncomeTaxAuthorityAxis", "country:CN"),)
    source: str = ""           # accession number or file


def company_facts(path_or_dict, concepts, fy: int, form: str = "10-K"):
    """Annual, non-dimensional facts for the given concepts and fiscal
    year from a companyfacts JSON. Picks the duration ending in fy."""
    d = path_or_dict if isinstance(path_or_dict, dict) else json.load(
        open(path_or_dict))
    out = {}
    for c in concepts:
        tax, name = c.split(":")
        node = d["facts"].get(tax, {}).get(name)
        if not node:
            continue
        for unit, rows in node["units"].items():
            cand = [r for r in rows if r.get("form") == form
                    and r.get("fy") == fy and r.get("fp") == "FY"
                    and r["end"][:4] == str(fy)
                    and (r.get("start") is None
                         or r["start"][:4] == str(fy))]
            if cand:
                r = cand[-1]
                out[c] = XFact(c, Decimal(str(r["val"])), unit,
                               r.get("start"), r["end"], (), r["accn"])
    return out


_CTX = re.compile(r'<xbrli:context id="([^"]+)">(.*?)</xbrli:context>', re.S)
_NF = re.compile(r'<ix:nonFraction([^>]*)>(.*?)</ix:nonFraction>', re.S)


def _attr(attrs, name):
    m = re.search(name + r'="([^"]*)"', attrs)
    return m.group(1) if m else None


def ixbrl_facts(html: str, concepts=None, source: str = ""):
    """Numeric facts from an inline XBRL document, with dimensions,
    scale and sign applied."""
    ctx = {}
    for cid, body in _CTX.findall(html):
        dims = tuple(re.findall(r'dimension="([^"]+)">([^<]+)<', body))
        start = re.search(r"<xbrli:startDate>([^<]+)<", body)
        end = re.search(r"<xbrli:(?:endDate|instant)>([^<]+)<", body)
        ctx[cid] = (start.group(1) if start else None,
                    end.group(1) if end else None, dims)
    out = []
    for attrs, inner in _NF.findall(html):
        name = _attr(attrs, "name")
        if concepts and name not in concepts:
            continue
        text = re.sub(r"<[^>]+>", "", inner).strip().replace(",", "")
        if _attr(attrs, "xsi:nil") == "true":
            continue
        fmt = _attr(attrs, "format") or ""
        if "zero" in fmt:                     # ixt:fixed-zero, num-dot-decimal zerodash
            text = "0"
        try:
            num = Decimal(text.strip("()"))
        except Exception:
            continue                          # text not a number: not a value
        val = num * (Decimal(10) ** int(_attr(attrs, "scale") or 0))
        if _attr(attrs, "sign") == "-":
            val = -val
        start, end, dims = ctx.get(_attr(attrs, "contextRef"), (None, None, ()))
        out.append(XFact(name, val, _attr(attrs, "unitRef") or "", start,
                         end, dims, source))
    return list(dict.fromkeys(out))           # same fact shown twice


def effective_rate(tax: Decimal, pretax: Decimal) -> Decimal:
    return (tax / pretax).quantize(Decimal("0.0001"))


# Members that are totals of the jurisdictions below them. A filer that
# tags both the total and its countries (on a second axis) is double
# counted by naive summing. A full XBRL processor reads the hierarchy
# from the filing's definition linkbase; this list is the shortcut.
TOTAL_MEMBERS = {"us-gaap:ForeignCountryMember", "us-gaap:DomesticCountryMember"}


def check_paid_by_jurisdiction(facts, end: str | None = None):
    """ASU 2023-09 disclosure: do federal + state + foreign (all
    jurisdictions, dimensional or not) add up to income taxes paid?
    Pass end ('2025-12-31') to keep one period."""
    if end:
        facts = [f for f in facts if f.end == end]
    def total(concept):
        rows = [f for f in facts if f.concept == concept]
        plain = [f for f in rows if not f.dims]
        if plain:                       # a total is reported: use it
            return plain[0].value
        tot = [f for f in rows if len(f.dims) == 1 and f.dims[0][1] in TOTAL_MEMBERS]
        if tot:                         # a total on the axis: use it
            return tot[0].value
        one = [f for f in rows if len(f.dims) == 1]
        return sum((f.value for f in one), Decimal(0))   # sum the members
    net = [f for f in facts if f.concept == "us-gaap:IncomeTaxesPaidNet"
           and not f.dims]
    parts = {c.split(":")[1]: total(c) for c in (
        "us-gaap:IncomeTaxPaidFederalAfterRefundReceived",
        "us-gaap:IncomeTaxPaidStateAndLocalAfterRefundReceived",
        "us-gaap:IncomeTaxPaidForeignAfterRefundReceived")}
    s = sum(parts.values(), Decimal(0))
    return {"parts": parts, "sum": s,
            "reported": net[0].value if net else None,
            "ties": bool(net) and s == net[0].value}
