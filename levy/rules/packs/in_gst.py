"""India GST on one supply: CGST + SGST within a state, IGST between states.

Sources: IGST Act, 2017 ss.7-8 (inter-State and intra-State supplies) and
s.5 (levy of IGST); CGST Act, 2017 s.9 (levy of CGST, with SGST levied
by each State's Act at the same rate). The rate is never chosen here: it
comes from the client's HSN rate master, which a person maintains.
"""
from __future__ import annotations

from datetime import date

from ...core.money import D
from ..factgraph import Cmp, Const, Dep, If, Mul, Round, Add
from ..pack import Param, RulePack, register


def _build(pk, d):
    w, dv = d.writable, d.derived
    w("/gst/supplierState", "text", source="Supplier GSTIN, first two digits")
    w("/gst/placeOfSupply", "text", source="Place of supply, IGST Act ss.10-13")
    w("/gst/taxableValue", "dollar", source="CGST Act s.15 value of supply (INR)")
    w("/gst/rate", "rate", source="Client HSN rate master (signed)")
    intra = Cmp(Dep("/gst/supplierState"), "==", Dep("/gst/placeOfSupply"))
    dv("/gst/intraState", "bool", intra, pk.src("supply_type"))
    half = Round(Mul(Dep("/gst/taxableValue"), Mul(Dep("/gst/rate"),
                                                   Const(D("0.5")))), 2)
    zero = Const(D(0))
    dv("/gst/cgst", "dollar", If(Dep("/gst/intraState"), half, zero),
       "CGST Act s.9")
    dv("/gst/sgst", "dollar", If(Dep("/gst/intraState"), half, zero),
       "State GST Act (same rate as CGST)")
    dv("/gst/igst", "dollar", If(Dep("/gst/intraState"), zero,
                                 Round(Mul(Dep("/gst/taxableValue"),
                                           Dep("/gst/rate")), 2)),
       "IGST Act s.5")
    dv("/gst/total", "dollar", Add([Dep("/gst/cgst"), Dep("/gst/sgst"),
                                    Dep("/gst/igst")]), "Invoice total tax")


register(RulePack(
    "in-gst", 2026, "India GST on a supply (FY 2026-27)",
    date(2026, 4, 1), date(2027, 3, 31),
    dict(supply_type=Param("location of supplier vs place of supply",
                           "IGST Act, 2017 ss.7-8")),
    _build))
