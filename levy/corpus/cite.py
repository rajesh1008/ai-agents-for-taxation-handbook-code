"""Citation parsing and normalisation (Chapter 14).

Practitioners write the same provision a dozen ways: "§ 164(b)(7)(A)(ii)",
"IRC 164(b)(7)", "26 U.S.C. § 164(b)(7)", "section 164(b)(7)". The corpus needs
one canonical identifier per provision so that a chunk, a cross-reference and a
citation in a draft can all be compared by string equality.

Canonical form:  <jurisdiction>/<instrument>/<section>[/<subdivision>...]
    us/irc/164/b/7/A/ii
    us/reg/1.6662-4/d/3/iii
    us/revproc/2025-32
    in/ita2025/393/2
    uk/vata1994/30
    eu/dir2006-112/art138
"""
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

_SUB = r"((?:\([0-9A-Za-z]{1,6}\))*)"


@dataclass(frozen=True, order=True)
class Cite:
    jurisdiction: str
    instrument: str
    section: str
    subdivisions: Tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return "/".join([self.jurisdiction, self.instrument, self.section,
                         *self.subdivisions])

    def parent(self) -> Optional["Cite"]:
        if not self.subdivisions:
            return None
        return Cite(self.jurisdiction, self.instrument, self.section,
                    self.subdivisions[:-1])

    def ancestors(self) -> List["Cite"]:
        out, c = [], self.parent()
        while c is not None:
            out.append(c)
            c = c.parent()
        return out

    def contains(self, other: "Cite") -> bool:
        """True if `other` is this provision or one of its subdivisions."""
        return (other.jurisdiction, other.instrument, other.section) == \
            (self.jurisdiction, self.instrument, self.section) and \
            other.subdivisions[:len(self.subdivisions)] == self.subdivisions

    def pretty(self) -> str:
        subs = "".join(f"({s})" for s in self.subdivisions)
        if self.instrument == "irc":
            return f"IRC § {self.section}{subs}"
        if self.instrument == "reg":
            return f"Treas. Reg. § {self.section}{subs}"
        if self.instrument in ("revproc", "revrul", "notice"):
            name = {"revproc": "Rev. Proc.", "revrul": "Rev. Rul.",
                    "notice": "Notice"}[self.instrument]
            return f"{name} {self.section}"
        if self.instrument.startswith("ita"):
            return f"s.{self.section}{subs} Income-tax Act, {self.instrument[3:]}"
        return f"{self.instrument} {self.section}{subs}"


def _subs(s: str) -> Tuple[str, ...]:
    return tuple(re.findall(r"\(([0-9A-Za-z]{1,6})\)", s or ""))


_PATTERNS = [
    # Treasury regulations: Treas. Reg. § 1.6662-4(d)(3)(iii); 26 CFR 1.6662-4
    (re.compile(r"(?:Treas\.?\s*Reg\.?|Reg\.|26\s*C\.?F\.?R\.?)\s*(?:§+\s*)?"
                r"(\d+\.\d+[A-Za-z]?(?:-\d+[A-Za-z]?)?)" + _SUB),
     lambda m: Cite("us", "reg", m.group(1), _subs(m.group(2)))),
    # Revenue procedures, rulings, notices: Rev. Proc. 2025-32
    (re.compile(r"Rev\.?\s*Proc\.?\s*(\d{2,4}-\d+)"),
     lambda m: Cite("us", "revproc", _year4(m.group(1)))),
    (re.compile(r"Rev\.?\s*Rul\.?\s*(\d{2,4}-\d+)"),
     lambda m: Cite("us", "revrul", _year4(m.group(1)))),
    (re.compile(r"\bNotice\s+(\d{4}-\d+)"),
     lambda m: Cite("us", "notice", m.group(1))),
    # India: s.393(2) of the Income-tax Act, 2025 / section 143(1)(a) ... 1961
    (re.compile(r"(?:\bs\.|\bsection\s+)(\d+[A-Z]{0,3})" + _SUB +
                r"[^.;]{0,40}?Income-tax Act,?\s*(1961|2025)"),
     lambda m: Cite("in", f"ita{m.group(3)}", m.group(1), _subs(m.group(2)))),
    # UK VAT Act 1994
    (re.compile(r"(?:\bs\.|\bsection\s+)(\d+[A-Z]?)" + _SUB +
                r"\s*(?:of\s+the\s+)?(?:VATA\s*1994|Value Added Tax Act 1994)"),
     lambda m: Cite("uk", "vata1994", m.group(1), _subs(m.group(2)))),
    (re.compile(r"Article\s+(\d+[a-z]?)" + _SUB +
                r"\s+of\s+(?:Council\s+)?Directive\s+(\d{4})/(\d+)/EC"),
     lambda m: Cite("eu", f"dir{m.group(3)}-{m.group(4)}", f"art{m.group(1)}",
                    _subs(m.group(2)))),
    # IRC: 26 U.S.C. § 164(b)(7) / IRC § 164 / § 164(b) / section 164(b)
    (re.compile(r"(?:26\s*U\.?S\.?C\.?\s*§*\s*|I\.?R\.?C\.?\s*§*\s*|§+\s*|"
                r"\b[Ss]ection\s+)(\d{1,4}[A-Z]{0,2})" + _SUB),
     lambda m: Cite("us", "irc", m.group(1), _subs(m.group(2)))),
]


def _year4(s: str) -> str:
    y, n = s.split("-")
    if len(y) == 2:
        y = ("19" if int(y) > 50 else "20") + y
    return f"{y}-{n}"


class BadCite(ValueError):
    pass


def parse(text: str) -> Cite:
    """Parse one citation; raise BadCite if the text is not a citation."""
    for rx, build in _PATTERNS:
        m = rx.search(text)
        if m:
            return build(m)
    raise BadCite(f"not a citation: {text!r}")


def find_all(text: str) -> List[Cite]:
    """Every citation in a passage, in order, without duplicates.

    Regulations and India/UK/EU patterns run first and their spans are masked,
    so "Treas. Reg. § 1.6662-4" is not also read as IRC section 1.
    """
    spans, found = [], []
    for rx, build in _PATTERNS:
        for m in rx.finditer(text):
            if any(a < m.end() and m.start() < b for a, b in spans):
                continue
            spans.append((m.start(), m.end()))
            found.append((m.start(), build(m)))
    out, seen = [], set()
    for _, c in sorted(found, key=lambda x: x[0]):
        if c.id not in seen:
            seen.add(c.id)
            out.append(c)
    return out


def from_id(cid: str) -> Cite:
    parts = cid.split("/")
    if len(parts) < 3:
        raise BadCite(cid)
    return Cite(parts[0], parts[1], parts[2], tuple(parts[3:]))
