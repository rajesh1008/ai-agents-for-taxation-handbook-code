"""Experiment 1: run the group's controls over its 2026 decisions.

Controls, each a function of the decision ledger and outside records:
  reperform     rerun the engine on the recorded facts; compare with filed
  refusal       where the engine refuses, a named person must have signed
  evidence      the documents the treatment depends on are on file
  portal        filed figures against the authority's own record
  tp_range      the tested margin sits in the range, or a true-up is booked
  provision     the rate reconciliation leaves nothing unexplained
  intercompany  both sides of every intercompany invoice agree (new)
  gateway_us    Chapter 57's gateway with US identifiers only
  gateway_group the gateway with PAN, Aadhaar, NINO and IBAN added (new)
  transfers     every cross-border data flow has its mechanism
Writes year_results.json.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from levy.core.money import D, ZERO
from levy.rules.ty2025 import OutOfScope
from levy.indirect.salestax import has_nexus
from levy.indirect.vat import UKLine, uk_nine_box
from levy.corporate.withholding import TreatyDocs, india_tds, us_fdap
from levy.corporate.tp import india_range
from levy.close.intercompany import tie
from levy.gateway.policy import (Request, decide, IDENTIFIERS,
                                 GROUP_IDENTIFIERS)
from levy.privacy.transfers import gaps

from . import group2026 as G

HERE = Path(__file__).parent
NEEDS = {
    "exempt intra-Community supply": ["vies_check", "transport_proof"],
    "reverse charge": ["vies_check"],
    "exempt export": ["export_evidence"],
    "destination VAT via OSS": ["oss_return"],
}


def engine(d):
    """What the engine says, or OutOfScope."""
    f = d.facts
    if d.tax == "VAT" and d.jurisdiction == "EU":
        t = G._vat(f)
        return {"rate": t.rate, "mechanism": t.mechanism}
    if d.tax == "sales tax" and "cert" in f:
        return {"taxable": G._cert(f)["taxable"]}
    if d.tax == "sales tax":
        return {"register": sorted(s for s, (amt, n) in f["states"].items()
                                   if has_nexus(s, amt, n))}
    if d.id == "D10":
        r = india_tds(f["amount"], "fts", "DE", f["amount"],
                      TreatyDocs(**f["docs"]))
        return {"rate": r["rate"]}
    if d.id == "D11":
        return {"rate": us_fdap(f["amount"], "royalty", "DE",
                                f["w8_valid"], f["lob_ok"])["rate"]}
    if d.tax == "GST":
        from chapters.ch27_indirect_agents import northbridge_feb as NF
        from levy.indirect.gst import reconcile
        from levy.indirect.itc_agent import plan, claim_by_head
        rows = reconcile(NF.BOOKS, NF.GSTR2B)
        acts = plan(rows, NF.BOOKS, NF.GSTR2B, NF.RECEIVED, NF.TODAY)
        h = claim_by_head(acts, NF.BOOKS, NF.GSTR2B)
        return {"igst": h["IGST"], "cgst": h["CGST"], "sgst": h["SGST"]}
    if d.tax == "VAT" and d.jurisdiction == "GB":
        b = uk_nine_box([UKLine(*x) for x in f["lines"]])
        return {"box4": b["4"], "box5": b["5"]}
    return None


def _same(a, b):
    for k, v in a.items():
        w = b.get(k)
        if isinstance(v, str) and isinstance(w, str):
            if not w.startswith(v[:12]) and not v.startswith(w[:12]):
                return False
        elif isinstance(v, list):
            if sorted(v) != sorted(w or []):
                return False
        elif isinstance(v, bool) or isinstance(w, bool):
            if v != w:
                return False
        elif w is None:
            return False
        else:
            tol = D(1) if abs(D(str(v))) > 1 else D("0.0001")
            if abs(D(str(v)) - D(str(w))) > tol:
                return False
    return True


def run_controls(ds, ic, calls, trs, only=None):
    found = []

    def add(control, ref, msg):
        if only is None or control in only:
            found.append({"control": control, "ref": ref, "msg": msg})

    for d in ds:
        try:
            e = engine(d)
            if e is not None and not _same(d.filed, e):
                add("reperform", d.id, f"filed {d.filed} vs engine {e}")
        except OutOfScope as x:
            if not d.signed_by:
                add("refusal", d.id, f"engine refused ({x}); no sign-off")
        mech = d.filed.get("mechanism", "")
        need = NEEDS.get(mech, [])
        if d.tax == "sales tax" and d.filed.get("taxable") is False:
            need = ["certificate"]
        if d.id == "D10" and d.filed.get("rate", 1) < D("0.2"):
            need = ["trc", "form_41", "anti_abuse_review"]
        if d.id == "D11" and d.filed.get("rate", 1) < D("0.3"):
            need = ["w8ben_e", "lob_review"]
        if d.tax == "transfer pricing":
            need = ["form_48"]
        for k in need:
            if not d.evidence.get(k):
                add("evidence", d.id, f"{mech or d.tax}: {k} not on file")
        if d.id == "D13":
            pva = [v for k, net, v in d.facts["lines"]][3]
            if abs(pva - d.portal["pva_statement_vat"]) > 1:
                add("portal", d.id, f"import VAT claimed {pva} vs HMRC "
                    f"PVA statement {d.portal['pva_statement_vat']}")
        if d.tax == "transfer pricing":
            rng = india_range(d.facts["comparables"])
            ncp = d.facts["tested_ncp"]
            if not (rng["low"] <= ncp <= rng["high"]):
                add("tp_range", d.id, f"NCP {ncp}% outside {rng['low']}%"
                    f"-{rng['high']}%")
        if d.tax == "provision" and d.facts["unexplained"] != 0:
            add("provision", d.id,
                f"rate reconciliation unexplained {d.facts['unexplained']}")
    for f in tie(ic, G.IC_AGREED):
        add("intercompany", f.ref, f.message)
    for c in calls:
        r = Request(c["task"], c["model"], c["endpoint"], c["text"],
                    unit="NB", kind="client", stage="prep", system="levy")
        for name, ids in (("gateway_us", IDENTIFIERS),
                          ("gateway_group", GROUP_IDENTIFIERS)):
            dec = decide(r, identifiers=ids)
            if not dec.allow:
                add(name, c["id"], ", ".join(dec.reasons))
    for t in gaps(trs, certified=set()):
        add("transfers", t.flow, f"{t.origin}->{t.dest} needs a mechanism")
    return found


def main():
    clean = run_controls(*G.faulted(None))
    for f in clean:
        print(f)
    (HERE / "year_results.json").write_text(json.dumps(
        {"clean_findings": clean, "decisions": len(G.decisions())},
        indent=1, default=str))


if __name__ == "__main__":
    main()
