"""Two clocks: which version of 164(b) governs a tax year, as known on a date.

    python -m chapters.ch14_authority_corpus.two_clocks
"""
import re
from datetime import date
from decimal import Decimal

from levy.core.money import D
from levy.corpus.versions import NoVersion

from .build_corpus import build

QUESTIONS = [   # (tax year, knowledge date)
    (2025, date(2025, 6, 1)),
    (2025, date(2025, 7, 5)),
    (2026, date(2026, 11, 16)),
    (2027, date(2026, 11, 16)),
    (2030, date(2026, 11, 16)),
]


def dollars(text: str) -> Decimal:
    m = re.search(r"\$([0-9,]+)", text)
    return D(m.group(1).replace(",", "")) if m else None


def salt_cap(c, year: int, known: date):
    """The joint-return cap before any phase-down, with the chunk that says so."""
    yb = date(year, 1, 1)
    b6 = c.lookup("us/irc/164/b/6/B", yb, known)
    if "$10,000" in b6.text:
        return D(10000), [b6]
    try:
        if year == 2025:
            ch = c.lookup("us/irc/164/b/7/A/i", yb, known)
            return dollars(ch.text), [b6, ch]
        if year == 2026:
            ch = c.lookup("us/irc/164/b/7/A/ii", yb, known)
            return dollars(ch.text), [b6, ch]
        if year >= 2030:
            ch = c.lookup("us/irc/164/b/7/A/iv", yb, known)
            return dollars(ch.text), [b6, ch]
        ch = c.lookup("us/irc/164/b/7/A/iii", yb, known)   # 101% of the prior year
        prior, used = salt_cap(c, year - 1, known)
        # The statute states no rounding rule; the IRS publishes the figure.
        return (prior * D("1.01")).quantize(D("0.01")), used + [ch]
    except NoVersion:
        raise


def run(verbose=True):
    c = build()
    rows = []
    for year, known in QUESTIONS:
        cap, used = salt_cap(c, year, known)
        rows.append((year, known, cap, used[-1].enacted_by))
        if verbose:
            print(f"TY{year} as known {known}: cap {cap:>10,}  "
                  f"from {used[-1].cite_id} ({used[-1].enacted_by})")
    return rows


if __name__ == "__main__":
    run()
