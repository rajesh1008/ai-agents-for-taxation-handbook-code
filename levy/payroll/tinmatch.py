"""W-9 to 1099 payee record, and a SIMULATED TIN Matching responder (Chapter 31).

Real TIN Matching runs in IRS e-Services and cannot be called from here. This module
reproduces its response codes (Publication 2108: 0 match, 1 missing or not nine digits,
2 not issued, 3 name/TIN mismatch, 6/7/8 matched when the TIN type is unknown) against a
synthetic table of "IRS records", so that the pipeline and its failure modes can be
tested. The name control used here is simplified: individuals, the first four letters
of the last name; entities, the first four characters of the name ignoring a leading
"The" and punctuation. Publication 1220 has the full rules.

W-9 rules (Form W-9, Rev. March 2024): a sole proprietor enters the individual name on
line 1 and any business or DBA name on line 2; a disregarded entity enters its owner's
name on line 1 and its own name on line 2; other entities enter the name on their tax
return on line 1.
"""
import re
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

CORP = {"c_corporation", "s_corporation", "llc_c", "llc_s"}


@dataclass(frozen=True)
class W9:
    id: str
    line1: str
    line2: str
    classification: str      # individual | c_corporation | s_corporation | partnership |
                             # llc_c | llc_s | llc_p | disregarded (owner individual)
    tin: str
    tin_type: str            # ssn | ein
    exempt_payee_code: str = ""
    category: str = "services"   # services | attorney | medical | rent


def name_control(name: str, individual: bool) -> str:
    s = re.sub(r"[^A-Za-z0-9&\- ]", "", name).upper().split()
    if not s:
        return ""
    if individual:
        return s[-1][:4]
    if s[0] == "THE" and len(s) > 2:
        s = s[1:]
    return "".join(s)[:4]


def payee_record(w: W9) -> dict:
    """What goes on the 1099 and into a TIN Matching request."""
    individual = w.classification in ("individual", "disregarded")
    problems = []
    if not w.line1.strip():
        problems.append("line 1 blank: request a new W-9")
    if w.classification == "disregarded" and w.tin_type == "ein":
        problems.append("disregarded entity with an EIN: confirm it is the owner's, "
                        "not the LLC's")
    name = w.line1.strip() or w.line2.strip()
    if w.classification in CORP and w.category not in ("attorney", "medical"):
        form = None
    else:
        form = "1099-MISC" if w.category in ("rent", "medical") else "1099-NEC"
    return {"id": w.id, "name": name, "second_name": w.line2.strip(),
            "tin": re.sub(r"\D", "", w.tin), "tin_type": w.tin_type,
            "individual_name_control": individual and w.tin_type == "ssn",
            "form_if_over_threshold": form, "problems": problems}


def simulate_match(records: Dict[str, Tuple[str, str]], name: str, tin: str,
                   tin_type: Optional[str], individual: bool) -> int:
    """records: tin -> (type, stored name control). Returns a Pub. 2108 response code."""
    d = re.sub(r"\D", "", tin or "")
    if len(d) != 9:
        return 1
    if d not in records:
        return 2
    kind, stored = records[d]
    if tin_type and tin_type != kind:
        return 3
    if name_control(name, individual) != stored:
        return 3
    if tin_type is None:
        return 6 if kind == "ssn" else 7
    return 0
