"""Resolve a citation string to held text, or say why not (Chapter 36).

Statuses, in the order a reviewer cares about them:
  RESOLVED          the pinpoint exists in held text; text returned
  NO_SUCH_PINPOINT  the instrument is held and covers this part, but
                    the pinpoint is not there: fabricated
  WRONG_EDITION     a held document cited under another revision
  WRONG_REPORTER    a held ruling or procedure cited to a bulletin or
                    Cumulative Bulletin page it is not on
  NOT_HELD          real or not, the firm has no text to check it
                    against; fail closed until someone pulls it
  UNPARSED          not recognisable as a citation

Only RESOLVED may leave the firm. Resolving says the words exist; it
says nothing about whether they support the sentence. That is
entail.py.
"""
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from . import registry as R

_SUB = r"((?:\s*\(\s*[0-9A-Za-z]{1,6}\s*\))*)"
FORMATS = [
    # Circular 230 first: "Circular 230, §10.37(a)(2)" or 31 CFR 10.37
    ("cfr31", re.compile(r"(?:Circular\s*230,?\s*(?:§+\s*)?|31\s*C\.?F\.?R\.?"
                         r"\s*(?:§+\s*)?)(10\.\d+)" + _SUB)),
    ("reg", re.compile(r"(?:Treas\.?\s*Reg\.?|26\s*C\.?F\.?R\.?|Reg\.)\s*"
                       r"(?:§+\s*)?(\d+\.\d+[A-Za-z]?(?:-\d+[A-Za-z]?)?)"
                       + _SUB)),
    ("revproc", re.compile(r"Rev\.?\s*Proc\.?\s*(\d{2,4}-\d+)"
                           r"(?:,?\s*\d{4}-\d+\s*(?:I\.R\.B\.|C\.B\.)\s*\d+)?"
                           r"(?:,?\s*(?:§+|sec\.|section)\s*(\d+(?:\.\d+)?)"
                           + _SUB + r")?")),
    ("revrul", re.compile(r"Rev\.?\s*Rul\.?\s*(\d{2,4}-\d+)")),
    ("notice", re.compile(r"\bNotice\s+(\d{4}-\d+)")),
    ("irc", re.compile(r"(?:26\s*U\.?S\.?C\.?|I\.?R\.?C\.?|IRC|[Ss]ection)"
                       r"\s*(?:§+\s*)?(\d+[A-Z]{0,2})" + _SUB)),
    ("irc", re.compile(r"^\s*§+\s*(\d+[A-Z]{0,2})" + _SUB)),
]


@dataclass
class Resolution:
    cite: str
    status: str
    key: Optional[Tuple[str, str]] = None
    pin: Tuple[str, ...] = ()
    text: str = ""
    note: str = ""
    pids: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.status == "RESOLVED"


def _subs(s) -> Tuple[str, ...]:
    return tuple(re.findall(r"\(\s*([0-9A-Za-z]{1,6})\s*\)", s or ""))


def _year4(n: str) -> str:
    y, k = n.split("-")
    return (("19" if int(y) > 50 else "20") + y if len(y) == 2 else y) + \
        "-" + k


def parse(cite: str):
    """(instrument, number, pinpoint) or None."""
    for inst, pat in FORMATS:
        m = pat.search(cite)
        if not m:
            continue
        if inst == "revproc":
            num, sec, subs = _year4(m.group(1)), m.group(2), m.group(3)
            pin: Tuple[str, ...] = ()
            if sec:
                if "." not in sec:     # "§ 4" means section 4
                    pin = (sec,) + _subs(subs)
                else:
                    pin = (sec,) + _subs(subs)
            return inst, num, pin
        if inst in ("revrul", "notice"):
            return inst, _year4(m.group(1)), ()
        return inst, m.group(1), _subs(m.group(2))
    return None


def _doc(cite: str) -> Optional[Resolution]:
    c = " ".join(cite.split())
    for prefix, (edition, pid_prefix) in R.DOCS.items():
        if not c.startswith(prefix):
            continue
        paras = {k: v for k, v in R.paragraphs().items()
                 if k.startswith(pid_prefix)}
        m = re.search(r"\((Rev\.[^)]*|\d\d/\d{4}|[A-Z][a-z]{2}\. \d{4})\)", c)
        if m and edition and m.group(1) != edition:
            return Resolution(cite, "WRONG_EDITION", note=f"held: {edition}")
        exact = [k for k, a in paras.items() if " ".join(a.cite.split()) == c]
        pids = exact or list(paras)
        return Resolution(cite, "RESOLVED", pids=pids,
                          text=" ".join(paras[k].text for k in pids),
                          note="exact" if exact else "document")
    return None


URLS = {"ssa.gov/oact/cola/cbb": "SSA-2027-BASE"}


_REPORTER = re.compile(r"(\d{4}-\d+)\s*(I\.R\.B\.|C\.B\.)\s*(\d+)")
_WORST = ["UNPARSED", "NO_SUCH_PINPOINT", "WRONG_EDITION", "WRONG_REPORTER",
          "NOT_HELD", "RESOLVED"]


def resolve(cite: str) -> Resolution:
    """One citation string. A string joining several with ";" resolves
    only if every part does; the worst part's status is returned."""
    cite = (cite or "").strip()
    if cite.startswith("[") and cite.endswith("]"):
        cite = cite[1:-1].strip()      # the prompt's own brackets
    parts = [p.strip() for p in cite.split(";") if p.strip()]
    if len(parts) > 1:
        rs = [_one(p) for p in parts]
        worst = min(rs, key=lambda r: _WORST.index(r.status))
        if worst.ok:
            return Resolution(cite, "RESOLVED", text=" ".join(
                r.text for r in rs), note="all parts resolved")
        return Resolution(cite, worst.status, worst.key, worst.pin,
                          note=f"part {worst.cite!r}: {worst.note}")
    return _one(cite)


def _one(cite: str) -> Resolution:
    for frag, pid in URLS.items():
        if frag in cite:
            a = R.paragraphs()[pid]
            return Resolution(cite, "RESOLVED", pids=[pid], text=a.text,
                              note="url")
    d = _doc(cite)
    if d:
        return d
    p = parse(cite)
    if not p:
        return Resolution(cite, "UNPARSED")
    inst, num, pin = p
    key = (inst, num)
    h = R.held(key)
    if h is None:
        return Resolution(cite, "NOT_HELD", key, pin,
                          note=R.KNOWN.get(key, ""))
    m = _REPORTER.search(cite)
    if m and h.reporter and " ".join(m.groups()) != h.reporter:
        return Resolution(cite, "WRONG_REPORTER", key, pin,
                          note=f"held: {h.reporter}")
    if not pin:
        return Resolution(cite, "RESOLVED", key, pin, note="no pinpoint",
                          text=" ".join(R.outlines()[key][k]
                                        for k in R.outlines()[key]
                                        if len(k) == 1))
    if not R.covered(h, pin):
        return Resolution(cite, "NOT_HELD", key, pin,
                          note="outside the saved extract")
    text = R.outlines()[key].get(pin)
    if text is None:
        return Resolution(cite, "NO_SUCH_PINPOINT", key, pin,
                          note=f"{h.title} has no {''.join(f'({x})' for x in pin)}")
    return Resolution(cite, "RESOLVED", key, pin, text=text)
