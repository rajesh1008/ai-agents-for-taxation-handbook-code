"""Export a prepared return as Levy-shaped XML (MeF-inspired, own names).

The official MeF Form 1040 schemas are distributed only through IRS
e-Services Secure Object Repository to Software Developers listed on an
e-file application (IRS release memo for TY2026 v5.0, 5 Nov 2026). Levy
therefore uses its own element names so the chapter can show the shape
without redistributing restricted schemas.
"""
from __future__ import annotations
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom

from ..individual.facts import Household
from .engine2026 import Return


def _money(parent, tag, value):
    el = SubElement(parent, tag)
    el.set("currency", "USD")
    el.text = f"{value:.2f}"
    return el


def to_levy_xml(ret: Return, household: Household, state=None) -> str:
    root = Element("LevyReturn")
    root.set("taxYear", str(ret.year))
    root.set("caseId", household.case_id)
    root.set("schemaNote",
             "Levy element names; not an IRS MeF submission schema")
    filer = SubElement(root, "Filer")
    SubElement(filer, "FilingStatus").text = household.filing_status.value
    SubElement(filer, "PrimaryAge").text = str(household.primary_age)
    if household.spouse_age is not None:
        SubElement(filer, "SpouseAge").text = str(household.spouse_age)
    deps = SubElement(root, "Dependents")
    for d in household.dependents:
        el = SubElement(deps, "Dependent")
        el.set("name", d.first_name)
        el.set("age", str(d.age_at_year_end))
        el.set("ctc", "true" if d.is_ctc_qualifying_child() else "false")
    fed = SubElement(root, "Federal1040")
    for key, val in ret.lines.items():
        tag = ("L" + key.replace(" ", "_").replace("/", "_")
               .replace("(", "").replace(")", "").replace("-", "_"))
        _money(fed, tag, val)
    if state is not None:
        st = SubElement(root, "StateReturn")
        st.set("form", state.form)
        st.set("jurisdiction", state.jurisdiction)
        for key, val in state.lines.items():
            _money(st, key.replace(" ", "_"), val)
    rough = tostring(root, encoding="unicode")
    return minidom.parseString(rough).toprettyxml(indent="  ")
