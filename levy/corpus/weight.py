"""What counts as authority, and how much it weighs (Chapter 14).

Encodes the list in Treas. Reg. § 1.6662-4(d)(3)(iii) (what is "authority" for
the substantial-authority standard) and the weighting factors in
(d)(3)(ii): relevance, persuasiveness, type of document, age. Relevance and
persuasiveness are judgements about facts; this module records only what can
be decided from the document itself, and leaves the rest to a person.
"""
from dataclasses import dataclass
from datetime import date
from typing import List

# Document types that the regulation lists as authority, in a rough order of
# weight by type alone (lower = heavier). The order is a firm convention, not a
# rule of law: the regulation ranks only some pairs (rev. rul. > PLR).
AUTHORITY_TYPES = {
    "code": 1, "treaty": 1,
    "reg_final": 2, "reg_temporary": 2, "reg_proposed": 3,
    "case_supreme": 2, "case_appellate": 3, "case_tax_court": 3, "case_district": 4,
    "rev_rul": 3, "rev_proc": 3, "notice": 4, "announcement": 4,
    "committee_report": 4, "blue_book": 5,
    "plr": 6, "tam": 6, "gcm": 6, "aod": 6,
    "press_release": 6,
}
# Common sources that are NOT on the list. They may be useful, and quoting
# them is fine, but they are not "authority" for substantial authority.
NOT_AUTHORITY = {"publication", "form_instructions", "irm", "faq", "treatise",
                 "periodical", "opinion_letter", "forum", "model_output"}
# Types whose age reduces weight under (d)(3)(ii).
AGE_SENSITIVE = {"plr", "tam", "gcm", "aod"}
# Cut-off dates in (d)(3)(iii): PLRs/TAMs issued after 31 Oct 1976; AODs/GCMs after 12 Mar 1981.
# (GCMs printed in pre-1955 Cumulative Bulletins are also authority; not modelled.)
CUTOFF = {"plr": date(1976, 10, 31), "tam": date(1976, 10, 31),
          "aod": date(1981, 3, 12), "gcm": date(1981, 3, 12)}


@dataclass
class Weight:
    doc_type: str
    is_authority: bool
    type_rank: int            # 0 when not authority
    notes: List[str]


def weigh(doc_type: str, issued: date, as_of: date, overruled: bool = False,
          revoked: bool = False, redacted: bool = False) -> Weight:
    notes: List[str] = []
    if doc_type in NOT_AUTHORITY:
        return Weight(doc_type, False, 0,
                      ["not authority under Treas. Reg. § 1.6662-4(d)(3)(iii); "
                       "cite the authority it relies on instead"])
    if doc_type not in AUTHORITY_TYPES:
        raise ValueError(f"unknown document type {doc_type!r}")
    if doc_type in CUTOFF and issued <= CUTOFF[doc_type]:
        return Weight(doc_type, False, 0, [f"{doc_type} issued on or before "
                                           f"{CUTOFF[doc_type]}: not authority"])
    if overruled or revoked:
        return Weight(doc_type, False, 0, ["overruled, modified or revoked: "
                                           "no longer authority to that extent"])
    rank = AUTHORITY_TYPES[doc_type]
    if doc_type in AGE_SENSITIVE:
        years = (as_of - issued).days / 365.25
        if years > 10:
            rank += 3
            notes.append(f"{years:.0f} years old: 'very little weight'")
        elif years > 5:
            rank += 1
            notes.append(f"{years:.0f} years old: less weight than a recent one")
    if redacted:
        rank += 1
        notes.append("information deleted: weight diminished")
    if doc_type in ("plr", "tam"):
        notes.append("may not be used or cited as precedent (section 6110(k)(3))")
    return Weight(doc_type, True, rank, notes)
