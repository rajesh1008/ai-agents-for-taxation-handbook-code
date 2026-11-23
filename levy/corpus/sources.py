"""Source registry: where each kind of authority comes from, under what licence,
and how often it changes (Chapter 14).

Every chunk in the corpus points back to one of these entries. A source that is
not registered cannot be ingested, and a source whose licence forbids it cannot
be stored, however useful its text would be.
"""
from dataclasses import dataclass
from enum import Enum

from levy.core.authority import AuthorityKind as K


class Use(Enum):
    INGEST = "store full text, retrieve, quote with citation"
    INGEST_WITH_COMMENTARY = "store for retrieval; quote only beside our own analysis"
    METADATA_ONLY = "store citation and summary we wrote; link to the text"
    EXCLUDED = "do not store"


@dataclass(frozen=True)
class Source:
    key: str
    name: str
    jurisdiction: str
    kind: K
    official: bool          # published by the body that made it, or its delegate
    licence: str
    use: Use
    refresh: str            # cadence we poll at, not how often it changes
    url: str


REGISTRY = {s.key: s for s in [
    Source("us-code", "United States Code, Title 26 (OLRC release points)", "US",
           K.STATUTE, True, "public domain (17 USC 105)", Use.INGEST, "on each release point",
           "https://uscode.house.gov/download/download.shtml"),
    Source("lii", "Cornell LII rendering of the US Code (unofficial)", "US", K.STATUTE, False,
           "statute text public domain; site terms govern bulk copying", Use.INGEST,
           "weekly; reconcile with OLRC release points",
           "https://www.law.cornell.edu/uscode/text/26"),
    Source("us-statutes", "Public laws and their effective-date notes (govinfo)", "US",
           K.STATUTE, True, "public domain (17 USC 105)", Use.INGEST, "on enactment",
           "https://www.govinfo.gov/app/collection/plaw"),
    Source("ecfr", "eCFR Title 26 with point-in-time versions", "US", K.REGULATION, False,
           "public domain (17 USC 105)", Use.INGEST, "daily",
           "https://www.ecfr.gov/api/versioner/v1/"),
    Source("fed-reg", "Federal Register (proposed, temporary, final regulations)", "US",
           K.REGULATION, True, "public domain (17 USC 105)", Use.INGEST, "daily",
           "https://www.federalregister.gov/"),
    Source("irb", "Internal Revenue Bulletin (rev. rulings, rev. procs, notices)", "US",
           K.BINDING_GUIDANCE, True, "public domain (17 USC 105)", Use.INGEST, "weekly",
           "https://www.irs.gov/irb"),
    Source("irs-forms", "IRS forms, instructions and publications (current and prior)", "US",
           K.OFFICIAL_GUIDANCE, True, "public domain (17 USC 105)", Use.INGEST, "weekly",
           "https://www.irs.gov/forms-instructions"),
    Source("irs-wd", "Written determinations (PLRs, TAMs) under section 6110", "US",
           K.BINDING_GUIDANCE, True, "public domain (17 USC 105)", Use.INGEST, "weekly",
           "https://www.irs.gov/written-determinations"),
    Source("tax-court", "US Tax Court opinions", "US", K.CASE, True,
           "public domain (17 USC 105)", Use.INGEST, "daily", "https://www.ustaxcourt.gov/"),
    Source("in-act-2025", "Income-tax Act, 2025 (in force 1 April 2026)", "IN", K.STATUTE, True,
           "Copyright Act 1957 s.52(1)(q)(ii): reproduce only with commentary",
           Use.INGEST_WITH_COMMENTARY, "on each Finance Act", "https://www.incometaxindia.gov.in/"),
    Source("in-act-1961", "Income-tax Act, 1961 (years before tax year 2026-27)", "IN",
           K.STATUTE, True, "Copyright Act 1957 s.52(1)(q)(ii): reproduce only with commentary",
           Use.INGEST_WITH_COMMENTARY, "frozen", "https://www.incometaxindia.gov.in/"),
    Source("in-cbdt", "CBDT circulars and notifications (Official Gazette)", "IN",
           K.BINDING_GUIDANCE, True, "Copyright Act 1957 s.52(1)(q)(i): Gazette matter",
           Use.INGEST, "weekly", "https://www.incometaxindia.gov.in/"),
    Source("in-gst", "CGST Act, rules and rate notifications (CBIC)", "IN", K.STATUTE, True,
           "Act: s.52(1)(q)(ii); notifications: s.52(1)(q)(i)", Use.INGEST_WITH_COMMENTARY,
           "weekly", "https://cbic-gst.gov.in/"),
    Source("uk-leg", "UK primary and secondary legislation (legislation.gov.uk)", "UK",
           K.STATUTE, True, "Open Government Licence v3.0", Use.INGEST, "weekly",
           "https://www.legislation.gov.uk/"),
    Source("eu-lex", "EU directives and regulations (EUR-Lex)", "EU", K.STATUTE, True,
           "reuse with acknowledgement (Commission Decision 2011/833/EU)", Use.INGEST, "weekly",
           "https://eur-lex.europa.eu/"),
    Source("treatise", "Commercial treatises and editorial commentary", "US", K.COMMENTARY,
           False, "subscription licence; check AI and storage terms", Use.METADATA_ONLY,
           "never", "(licensed vendor)"),
    Source("forum", "Practitioner forums and blogs", "US", K.COMMENTARY, False,
           "third-party copyright", Use.EXCLUDED, "never", "(various)"),
]}


class UnregisteredSource(KeyError):
    pass


def source(key: str) -> Source:
    try:
        return REGISTRY[key]
    except KeyError:
        raise UnregisteredSource(f"{key!r} is not a registered source") from None


def may_store_text(key: str) -> bool:
    return source(key).use in (Use.INGEST, Use.INGEST_WITH_COMMENTARY)


def may_quote_bare(key: str) -> bool:
    """May a client letter quote this source's text with no analysis around it?"""
    return source(key).use == Use.INGEST
