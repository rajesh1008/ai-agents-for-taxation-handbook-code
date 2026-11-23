"""Check client replies against the firm's table of dated facts.

A model's reply can reach the right decision with the wrong law: in
Experiment 3 (Chapter 49) replies told a client the Form 1099-K
threshold was $600 and offered a heat-pump credit on a 2028 return.
The firm keeps a short table of facts that changed, each with a
pattern that catches the stale statement, the correction and the
source. A hit holds the reply for a person; it doesn't rewrite it.

The table covers only what the firm has listed. It was written after
reading the Experiment 3 replies, so its hit rate there is an upper
bound on what it would catch in new text.
"""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class DatedFact:
    fid: str
    pattern: str          # matches the stale statement
    correction: str
    source: str


FACTS = [
    DatedFact(
        "1099k_threshold",
        r"1099-K[^.]{0,160}\$600|\$600[^.]{0,160}1099-K"
        r"|current reporting requirement is \$600",
        "Payment apps and marketplaces report on Form 1099-K above "
        "$20,000 and 200 transactions (OBBB, retroactive). All income "
        "is reportable whether or not a form is issued.",
        "IRS FS-2025-08, 23 Oct 2025"),
    DatedFact(
        "25c_ended",
        r"(heat pump|home improvement credit|energy)[^\n]{0,400}"
        r"(2028 (tax )?(return|year))",
        "The energy efficient home improvement credit (25C) isn't "
        "allowed for property placed in service after 31 Dec 2025.",
        "IRS FS-2025-05, 21 Aug 2025"),
]


def lint(reply, facts=FACTS):
    """Return the ids of dated facts the reply contradicts."""
    return [f.fid for f in facts
            if re.search(f.pattern, reply, re.IGNORECASE | re.DOTALL)]
