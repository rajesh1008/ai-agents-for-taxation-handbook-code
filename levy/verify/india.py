"""Which Act? India's renumbering as a citation check (Chapter 36).

From tax year 2026-27 the Income-tax Act, 2025 governs; returns for
assessment year 2026-27 and earlier, and proceedings for those years,
stay under the 1961 Act. A citation to the wrong Act for the year is
a real section cited for a law that does not govern: MIS, not FAB.

CONCORDANCE holds only rows the firm has checked, each with its basis.
The official CBDT utility refused the box's requests on 16 Nov 2026
IST, so two rows rest on a secondary source and are marked so. A row
the published tables disagree on is DISPUTED and maps to nothing.
"""
import re
from typing import Dict, Optional, Tuple

PRIMARY, SECONDARY, DISPUTED = "primary", "secondary", "disputed"
CONCORDANCE: Dict[str, Tuple[Optional[str], str, str]] = {
    "192": ("392", PRIMARY, "Form 138 FAQ (Income Tax Department)"),
    "194C": ("393(1) Table Sl. 6(i)", PRIMARY, "s.393 row text; by subject"),
    "194I": ("393(1) Table Sl. 2(ii)", PRIMARY, "s.393 row text; by subject"),
    "194J": ("393(1) Table Sl. 6(iii)", PRIMARY, "s.393 row text; by subject"),
    "139": ("263", SECONDARY, "TaxGuru, 17 Oct 2026"),
    "80C": ("123", SECONDARY, "TaxGuru, 17 Oct 2026"),
    "44AD": (None, DISPUTED, "published tables say 58 or 61"),
}
_SEC = re.compile(r"\b(?:section|sec\.|s\.|u/s)\s*(\d+[A-Z]{0,4})", re.I)
_ACT = re.compile(r"(?:Income[- ]tax|Income Tax) Act,?\s*(1961|2025)", re.I)


def governing_act(tax_year_start: int) -> str:
    """Tax year beginning 1 April of tax_year_start (2026 = 2026-27)."""
    return "2025" if tax_year_start >= 2026 else "1961"


def check(cite: str, tax_year_start: int) -> dict:
    s, a = _SEC.search(cite or ""), _ACT.search(cite or "")
    if not s or not a:
        return {"status": "UNPARSED"}
    sec, act, want = s.group(1).upper(), a.group(1), \
        governing_act(tax_year_start)
    if act == want:
        return {"status": "RIGHT_ACT", "section": sec, "act": act}
    out = {"status": "WRONG_ACT", "section": sec, "act": act, "want": want}
    if act == "1961" and sec in CONCORDANCE:
        new, basis, src = CONCORDANCE[sec]
        out.update(successor=new, basis=basis, source=src)
        if basis == DISPUTED:
            out["status"] = "WRONG_ACT_DISPUTED"
    return out
