"""The tax ontology: which kinds of node exist and which relations may
join them. The graph refuses an edge the ontology does not allow, so a
typo ("Line FLOWS_TO Provision") fails at build time instead of quietly
producing a path no reviewer would accept.

Node types (classes) and relation types are deliberately few. Every
relation is directional and is read "source REL target".
"""
from __future__ import annotations

NODE_TYPES = {
    "Person":       "an individual taxpayer or owner",
    "Entity":       "a legal entity: company, partnership, LLC, trust",
    "Jurisdiction": "a taxing authority: us, us-in, in, de, gb",
    "TaxYear":      "a taxpayer's year, e.g. 2025 calendar",
    "Form":         "a return, schedule or information return, by revision",
    "Line":         "a line or box on a form",
    "Provision":    "a unit of law with a canonical id (us/irc/179/b/1)",
    "Publication":  "explanatory, non-authority text (IRS Pub 17 #594)",
    "Term":         "a word people use for a concept ('daycare')",
    "Fact":         "a value for a taxpayer, year and line, with provenance",
    "Document":     "a source document (W-2, K-1, invoice)",
    "Concept":      "an XBRL concept (us-gaap:IncomeTaxExpenseBenefit)",
}

# relation -> set of allowed (source type, target type)
RELATIONS = {
    "OWNS":         {("Person", "Entity"), ("Entity", "Entity")},
    "FILES":        {("Person", "Form"), ("Entity", "Form")},
    "ISSUES":       {("Entity", "Form")},           # e.g. a K-1 to an owner
    "HAS_LINE":     {("Form", "Line")},
    "FLOWS_TO":     {("Line", "Line")},
    "GOVERNED_BY":  {("Line", "Provision")},
    "LIMITED_BY":   {("Line", "Provision"), ("Provision", "Provision")},
    "CITES":        {("Provision", "Provision")},
    "USES_TERM":    {("Provision", "Provision")},   # term defined in target
    "EXPLAINS":     {("Publication", "Provision"), ("Publication", "Line")},
    "MEANS":        {("Term", "Provision"), ("Term", "Line")},
    "REPORTED_ON":  {("Fact", "Line")},
    "EVIDENCED_BY": {("Fact", "Document")},
    "FOR":          {("Fact", "Person"), ("Fact", "Entity"),
                     ("Fact", "TaxYear"), ("Form", "TaxYear")},
    "TAGGED_AS":    {("Fact", "Concept")},
    "IN":           {("Entity", "Jurisdiction"), ("Provision", "Jurisdiction"),
                     ("Form", "Jurisdiction")},
}

# Relations an answer may follow to reach *authority*; the rest carry
# structure (ownership, evidence) or explanation and are never cited.
AUTHORITY_RELATIONS = {"GOVERNED_BY", "LIMITED_BY", "CITES", "USES_TERM"}


class OntologyError(ValueError):
    pass


def check_node(ntype: str) -> None:
    if ntype not in NODE_TYPES:
        raise OntologyError(f"unknown node type {ntype!r}")


def check_edge(rel: str, src_type: str, dst_type: str) -> None:
    if rel not in RELATIONS:
        raise OntologyError(f"unknown relation {rel!r}")
    if (src_type, dst_type) not in RELATIONS[rel]:
        raise OntologyError(f"{src_type} {rel} {dst_type} is not allowed")
