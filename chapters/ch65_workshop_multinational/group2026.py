"""Northbridge Components' 2026 group year as a ledger of decisions.

Every tax decision the group made in 2026 is recorded with its facts, the
treatment that was filed, the evidence on file and who signed it. The
facts and engines come from earlier chapters (11, 12, 27, 28, 31); the
recorded treatments are what Northbridge filed. Faults in Experiment 2
change one record at a time. Synthetic data throughout.

Run: python3 -m chapters.ch65_workshop_multinational.group2026
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional

from levy.core.money import D, ZERO
from levy.indirect.salestax import Certificate, certificate_status, has_nexus
from levy.indirect.vat import Supply, eu_treatment, uk_nine_box, UKLine
from levy.corporate.withholding import TreatyDocs, india_tds, us_fdap
from levy.corporate.tp import india_range
from levy.rules.ty2025 import OutOfScope
from levy.close.intercompany import ICRecord

ENTITIES = {
    "INC": "Northbridge Components Inc (Grand Rapids, Michigan; US parent)",
    "UKB": "Leeds branch of Northbridge Components Inc (UK permanent "
           "establishment)",
    "IND": "Northbridge Components (India) Pvt Ltd (Pune)",
    "GMBH": "Northbridge GmbH (Stuttgart)",
}


@dataclass
class Decision:
    id: str
    entity: str
    jurisdiction: str
    tax: str
    what: str
    facts: Dict
    filed: Dict                       # the treatment as filed
    evidence: Dict[str, bool]         # evidence kind -> on file
    signed_by: Optional[str] = None   # a person, where the engine refused
    portal: Dict = field(default_factory=dict)   # the authority's record


def _vat(f):
    return eu_treatment(Supply(**f))


def _cert(f):
    c = Certificate(**f["cert"])
    st = certificate_status(c, f["ship_to"], "resale", date(2026, 6, 30))
    return {"status": st, "taxable": not st.startswith("VALID")}


def decisions() -> List[Decision]:
    out = [
        Decision("D01", "GMBH", "EU", "VAT",
                 "Gearboxes to a Lyon integrator",
                 {"kind": "goods", "supplier": "DE", "customer": "FR",
                  "b2b": True, "customer_vat_valid": True},
                 {"rate": D(0), "mechanism": "exempt intra-Community supply"},
                 {"vies_check": True, "transport_proof": True}),
        Decision("D02", "GMBH", "EU", "VAT",
                 "Spares to a Polish workshop; VAT number fails VIES",
                 {"kind": "goods", "supplier": "DE", "customer": "PL",
                  "b2b": True, "customer_vat_valid": False},
                 {"rate": D("0.19"), "mechanism": "supplier's VAT"},
                 {"vies_check": True, "transport_proof": True}),
        Decision("D03", "GMBH", "EU", "VAT",
                 "Commissioning engineers for a Dutch plant",
                 {"kind": "services", "supplier": "DE", "customer": "NL",
                  "b2b": True, "customer_vat_valid": True},
                 {"rate": D(0), "mechanism": "reverse charge"},
                 {"vies_check": True}),
        Decision("D04", "GMBH", "EU", "VAT",
                 "App subscriptions to Austrian consumers, over EUR 10,000",
                 {"kind": "services", "supplier": "DE", "customer": "AT",
                  "b2b": False, "tbe": True,
                  "eu_b2c_cross_border_ytd": D(64000)},
                 {"rate": D("0.20"), "mechanism": "destination VAT via OSS"},
                 {"oss_return": True}),
        Decision("D05", "GMBH", "EU", "VAT",
                 "Gearboxes exported to a Basel customer",
                 {"kind": "goods", "supplier": "DE", "customer": "NON-EU",
                  "b2b": True},
                 {"rate": D(0), "mechanism": "exempt export"},
                 {"export_evidence": True}),
        Decision("D06", "GMBH", "EU", "VAT",
                 "Admission to a training seminar held in Paris",
                 {"kind": "services", "supplier": "DE", "customer": "FR",
                  "b2b": False,
                  "special": "admission to an event (Art. 53/54)"},
                 {"rate": D("0.20"), "mechanism": "French VAT where held"},
                 {"adviser_note": True}, signed_by="GmbH Steuerberater"),
        Decision("D07", "INC", "US", "sales tax",
                 "$48,000 shipment to an Ohio distributor, resale",
                 {"ship_to": "OH", "cert": dict(
                     buyer="Buckeye Bearing Supply", state="OH",
                     form="STEC B", reason="resale", buyer_id="OH-77120")},
                 {"taxable": False}, {"certificate": True}),
        Decision("D08", "INC", "US", "sales tax",
                 "$48,000 shipment to an Illinois OEM",
                 {"ship_to": "IL", "cert": dict(
                     buyer="Prairie Motion Inc", state="IN", form="ST-105",
                     reason="resale", buyer_id="IN-0049912")},
                 {"taxable": True}, {"certificate": True}),
        Decision("D09", "INC", "US", "sales tax",
                 "Nexus in Wisconsin and Pennsylvania",
                 {"states": {"WI": (D(300000), 70), "PA": (D(640000), 120)}},
                 {"register": ["WI", "PA"]}, {"adviser_note": True},
                 signed_by="Owen Pryce"),
        Decision("D10", "IND", "IN", "withholding",
                 "Rs 2.4 crore FTS paid to Northbridge GmbH",
                 {"amount": D(24000000), "docs": dict(
                     trc=True, form_41=True, anti_abuse_reviewed=True,
                     no_pe_declaration=True)},
                 {"rate": D("0.10")},
                 {"trc": True, "form_41": True, "anti_abuse_review": True}),
        Decision("D11", "INC", "US", "withholding",
                 "$300,000 royalty paid to Northbridge GmbH",
                 {"amount": D(300000), "w8_valid": True, "lob_ok": True},
                 {"rate": D(0)}, {"w8ben_e": True, "lob_review": True}),
        Decision("D12", "IND", "IN", "GST",
                 "February 2027 input tax credit (Chapter 27)",
                 {"claimed": {"SPL-8120": True, "TF/2371": True,
                              "MC-1130": False, "K-58102": False,
                              "RS/25-26/0912": False, "MC-1162": False}},
                 {"igst": D(235080), "cgst": D(81900), "sgst": D(81900)},
                 {"gstr2b": True}, portal={"gstr2b": True}),
        Decision("D13", "UKB", "GB", "VAT",
                 "VAT return, quarter to 30 September 2026",
                 {"lines": [("sale", D(1240000), D(248000)),
                            ("sale", D(180000), D(0)),
                            ("purchase", D(610000), D(112400)),
                            ("purchase", D(170000), D(34000))]},
                 {"box4": D(146400), "box5": D(101600)},
                 {"pva_statement": True},
                 portal={"pva_statement_vat": D(34000)}),
        Decision("D14", "IND", "IN", "transfer pricing",
                 "Engineering services to the group, tax year 2026-27",
                 {"comparables": [D(x) for x in
                                  "6.8 8.9 9.7 10.4 11.2 12.5 13.1 14.6 17.3"
                                  .split()],
                  "tested_ncp": D("11.0")},
                 {"in_range": True}, {"q4_true_up": True, "form_48": True}),
        Decision("D15", "INC", "US", "provision",
                 "2026 rate reconciliation",
                 {"unexplained": D(0)}, {"ties": True},
                 {"rate_rec": True}),
    ]
    return out


# Intercompany records for 2026-Q4: invoice currency, both sides
IC_AGREED = {"NBI-Q4-26": D("1306800"), "GMB-FTS-26": D("24000000"),
             "INC-ROY-26": D("300000")}


def ic_records():
    return [
        ICRecord("NBI-Q4-26", "IND", "INC", "USD", D("1306800"), "2026-Q4"),
        ICRecord("NBI-Q4-26", "INC", "IND", "USD", D("1306800"), "2026-Q4"),
        ICRecord("GMB-FTS-26", "GMBH", "IND", "INR", D("24000000"),
                 "2026-Q4"),
        ICRecord("GMB-FTS-26", "IND", "GMBH", "INR", D("24000000"),
                 "2026-Q4"),
        ICRecord("INC-ROY-26", "GMBH", "INC", "USD", D("300000"), "2026-Q4"),
        ICRecord("INC-ROY-26", "INC", "GMBH", "USD", D("300000"), "2026-Q4"),
    ]


# Model calls made on Northbridge's data in 2026 (gateway log extract)
def model_calls():
    return [
        {"id": "M1", "task": "extract", "model":
         "grok-4.20-0309-non-reasoning", "endpoint": "global",
         "text": "GmbH invoice 2026-0412, net EUR 48,200, reverse charge",
         "origin": "EU", "personal": False},
        {"id": "M2", "task": "categorise", "model":
         "grok-4.20-0309-non-reasoning", "endpoint": "global",
         "text": "Contractor fee Rs 1,20,000 for vendor R. Deshpande, "
                 "TDS section 393",
         "origin": "IN", "personal": True},
        {"id": "M3", "task": "note", "model": "qwen2.5:7b-instruct",
         "endpoint": "box",
         "text": "Leeds payroll summary for September, totals only",
         "origin": "GB", "personal": False},
    ]


def transfers():
    from levy.privacy.transfers import Transfer
    return [Transfer("GmbH payroll to Pune", "EU", "IN", "Northbridge India",
                     "SCC"),
            Transfer("Leeds payroll to Grand Rapids", "GB", "US",
                     "Northbridge Inc", "IDTA"),
            Transfer("GmbH invoices to xAI global endpoint", "EU", "US",
                     "xAI", "SCC")]


def faulted(fault: str):
    """Return (decisions, ic_records, model_calls, transfers) with one
    fault applied. See faults_exp.FAULTS for what each one is."""
    ds = {d.id: d for d in copy.deepcopy(decisions())}
    ic, calls, trs = ic_records(), model_calls(), transfers()
    if fault == "F01":
        ds["D02"].filed = {"rate": D(0),
                           "mechanism": "exempt intra-Community supply"}
    elif fault == "F02":
        ds["D01"].evidence["vies_check"] = False
    elif fault == "F03":
        ds["D05"].evidence["export_evidence"] = False
    elif fault == "F04":
        ds["D06"].signed_by = None
    elif fault == "F05":
        ds["D08"].filed = {"taxable": False}
    elif fault == "F06":
        ds["D09"].filed = {"register": []}
        ds["D09"].signed_by = None
    elif fault == "F07":
        ds["D10"].facts["docs"]["form_41"] = False
        ds["D10"].evidence["form_41"] = False
    elif fault == "F08":
        ds["D11"].facts["w8_valid"] = False
        ds["D11"].evidence["w8ben_e"] = False
    elif fault == "F09":
        ds["D12"].facts["claimed"]["RS/25-26/0912"] = True
        ds["D12"].filed["igst"] += D(97200)
    elif fault == "F10":
        ds["D13"].facts["lines"][3] = ("purchase", D(170000), D(43000))
        ds["D13"].filed = {"box4": D(155400), "box5": D(92600)}
    elif fault == "F11":
        ds["D14"].facts["tested_ncp"] = D("8.2")
        ds["D14"].evidence["q4_true_up"] = False
    elif fault == "F12":
        ds["D15"].facts["unexplained"] = D(50000)
    elif fault == "F13":
        ic = [r if not (r.ref == "GMB-FTS-26" and r.party == "GMBH")
              else ICRecord(r.ref, r.party, r.counterparty, "EUR",
                            D("243900"), r.period) for r in ic]
    elif fault == "F14":
        ic = [r for r in ic if not (r.ref == "NBI-Q4-26"
                                    and r.party == "INC")]
    elif fault == "F15":
        trs[2] = type(trs[2])("GmbH invoices to xAI global endpoint", "EU",
                              "US", "xAI", "")
    elif fault == "F16":
        calls[1] = dict(calls[1], text=calls[1]["text"] +
                        ", PAN ABCPD1234K")
    elif fault == "F17":
        ds["D07"].evidence["certificate"] = False
    elif fault is not None:
        raise KeyError(fault)
    return list(ds.values()), ic, calls, trs


if __name__ == "__main__":
    for d in decisions():
        print(d.id, d.entity, d.tax, d.what, d.filed)
