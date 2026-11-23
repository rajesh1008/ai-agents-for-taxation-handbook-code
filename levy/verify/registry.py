"""What the firm holds: sources, editions and coverage (Chapter 36).

A citation can only be checked against text the firm has saved. Each
held instrument names its file, its parser, its edition where it has
one, and its coverage: the pinpoints the saved extract really contains.
A pinpoint outside the coverage is NOT_HELD, even when the parser found
a marker for it (the 301.7701-3 extract carries paragraph (f)(5)
without its heading, and the parser files it under (c)).

KNOWN records instruments the firm has checked but not saved, with what
they are about. They resolve as NOT_HELD; the note tells the reviewer
what was found.
"""
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Dict, Optional, Tuple

from levy.research.authorities import load as load_paragraphs
from . import outline

CH = Path(__file__).resolve().parents[2] / "chapters"
S29 = CH / "ch29_research_planning" / "sources"


@dataclass(frozen=True)
class Held:
    key: Tuple[str, str]          # (instrument, number)
    file: str
    parser: str                   # code | cfr | revproc
    coverage: Tuple[Tuple[str, ...], ...]
    section: Optional[str] = None
    title: str = ""
    reporter: str = ""            # e.g. "2013-36 I.R.B. 173"


HELD = [
    Held(("irc", "1362"), "us_irc_1362.txt", "code",
         (("a",), ("b",), ("c",)), title="IRC § 1362"),
    Held(("reg", "301.7701-3"), "us_reg_301_7701_3.txt", "cfr",
         (("c", "1"), ("g",), ("h", "3")),
         title="Treas. Reg. § 301.7701-3"),
    Held(("cfr31", "10.37"), "us_c230_10_37.txt", "cfr", ((),),
         title="31 C.F.R. § 10.37 (Circular 230)"),
    Held(("revproc", "2013-30"), "us_revproc_2013_30.txt", "revproc",
         (("4",), ("4.01",), ("4.02",), ("4.03",), ("4.04",), ("4.05",),
          ("5",), ("5.01",), ("5.02",), ("5.03",), ("5.04",)),
         title="Rev. Proc. 2013-30", reporter="2013-36 I.R.B. 173"),
    Held(("revproc", "2026-35"), "us_revproc_2026_35.txt", "revproc",
         (("3.01",), ("3.03",), ("3.05",), ("3.15",), ("3.28",)),
         section="3", title="Rev. Proc. 2026-35"),
]

# Documents held as cut paragraphs (Chapter 29): title prefix -> edition
DOCS = {
    "Instructions for Form 2553": ("Rev. Dec. 2020", "I2553-"),
    "IRS Pub. 3402": ("03/2020", "PUB3402-"),
    "SSA, Contribution and Benefit Base": ("2027", "SSA-2027-"),
    "IRS, S Corporation Compensation": ("", "IRS-"),
    "Markwood, The Tax Adviser": ("Apr. 2020", "TA-2020-"),
}

KNOWN = {
    ("revproc", "2026-19"): "real; foreign insurers' domestic asset/"
    "liability percentages under section 842(b); no 2027 inflation "
    "figures (Chapter 34 check)",
}


@lru_cache(maxsize=None)
def outlines() -> Dict[Tuple[str, str], Dict[tuple, str]]:
    out = {}
    for h in HELD:
        text = (S29 / h.file).read_text()
        if h.parser == "revproc":
            o = outline.revproc(text, h.section)
        else:
            o = outline.statute(text, outline.CODE if h.parser == "code"
                                else outline.CFR)
        out[h.key] = o
    return out


def held(key) -> Optional[Held]:
    return next((h for h in HELD if h.key == key), None)


def covered(h: Held, pin: tuple) -> bool:
    """True if the extract is meant to contain this pinpoint."""
    return any(pin[:len(c)] == c for c in h.coverage)


@lru_cache(maxsize=None)
def paragraphs():
    return load_paragraphs()
