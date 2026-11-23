"""Normalising sections, subsections and cross-references (Chapter 14).

US statutes nest five levels deep with their own markers:
    (a) lowercase letter  -> subsection
    (1) number            -> paragraph
    (A) uppercase letter  -> subparagraph
    (i) lowercase roman   -> clause
    (I) uppercase roman   -> subclause
"(i)" can be the ninth subsection or the first clause, and "(I)" the ninth
subparagraph or the first subclause; the splitter decides from what came before.
"""
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

from .cite import Cite, find_all

_ROMAN = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x",
          "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx"}
_MARK = re.compile(r"(?:(?<=^)|(?<=\s)|(?<=—))\(([0-9]{1,3}|[a-z]{1,5}|[A-Z]{1,5})\)\s")


def _fits(mark: str, depth: int) -> bool:
    if depth == 1:
        return mark.isdigit()
    if depth == 0:
        return mark.islower()
    if depth == 2:
        return mark.isupper()
    if depth == 3:
        return mark in _ROMAN
    return mark.isupper() and mark.lower() in _ROMAN


def level_of(mark: str, prev: List[Tuple[int, str]]) -> int:
    """0 subsection, 1 paragraph, 2 subparagraph, 3 clause, 4 subclause."""
    if mark.isdigit():
        return 1
    lower_roman = mark in _ROMAN
    upper_roman = mark.lower() in _ROMAN and mark.isupper()
    last = {lvl: m for lvl, m in prev}

    def next_letter(m: Optional[str]) -> Optional[str]:
        return chr(ord(m) + 1) if m and len(m) == 1 else None

    if mark.islower():
        if not lower_roman:
            return 0
        # "(i)" after "(h)" at subsection level is a letter; otherwise a clause.
        if len(mark) == 1 and next_letter(last.get(0)) == mark and 3 not in last:
            return 0
        if mark == "v" and last.get(0) == "u":
            return 0
        if mark == "x" and last.get(0) == "w":
            return 0
        return 3
    if not upper_roman:
        return 2
    if len(mark) == 1 and next_letter(last.get(2)) == mark and 4 not in last:
        return 2
    return 4


@dataclass
class Provision:
    cite: Cite
    text: str


def split(section: Cite, text: str) -> List[Provision]:
    """Split a section's text into its smallest numbered provisions.

    Each provision keeps its own words plus nothing else; its parent chain is in
    its citation. Text before the first marker belongs to the section itself.
    """
    out: List[Provision] = []
    stack: List[Tuple[int, str]] = []
    pos, cur = 0, list(section.subdivisions)
    text = _mask(text)
    matches = list(_MARK.finditer(text))
    if not matches:
        return [Provision(section, _unmask(text.strip()))]
    head = text[:matches[0].start()].strip()
    if head:
        out.append(Provision(section, _unmask(head)))
    base = len(section.subdivisions)
    for i, m in enumerate(matches):
        mark = m.group(1)
        lvl = level_of(mark, stack)
        if not stack and _fits(mark, base):
            lvl = base          # first marker sits one level below the section given
        stack = [(l, k) for l, k in stack if l < lvl] + [(lvl, mark)]
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        subs = tuple(section.subdivisions) + tuple(k for l, k in stack if l >= base)
        out.append(Provision(Cite(section.jurisdiction, section.instrument,
                                  section.section, subs), _unmask(text[m.end():end].strip())))
    return out


_M = r"\([0-9A-Za-z]{1,5}\)"
_REL = re.compile(r"\b(subsection|paragraph|subparagraph|clause|subclause)s?\s+"
                  r"((?:" + _M + r")+(?:\s*,?\s*(?:and|or)?\s*(?:" + _M + r")+)*)"
                  r"(?:\s+of\s+(this\s+subsection|this\s+section|"
                  r"(subsection|paragraph|subparagraph)\s+((?:" + _M + r")+)|"
                  r"section\s+(\d{1,4}[A-Z]{0,2})))?")
_SECLIST = re.compile(r"\bsections\s+\d{1,4}[A-Z]{0,2}(?:\s*,\s*(?:and\s+|or\s+)?\d{1,4}[A-Z]{0,2})+|"
                      r"\bsection\s+\d{1,4}[A-Z]{0,2}(?:\s*,\s*(?:and\s+|or\s+)?\d{1,4}[A-Z]{0,2})+")
_DEPTH = {"subsection": 0, "paragraph": 1, "subparagraph": 2, "clause": 3, "subclause": 4}


def _cls(mark: str) -> str:
    return "d" if mark.isdigit() else ("l" if mark.islower() else "u")


def _refs(text: str):
    """Cross-reference matches, trimmed where a list runs into a new provision.

    "subsection (a)(1), and (B) the aggregate" is a reference to (a)(1)
    followed by subparagraph (B), not a list; a list continues only with
    markers of the same class as its first one.
    """
    for m in _REL.finditer(text):
        groups = list(re.finditer(r"(?:\([0-9A-Za-z]{1,5}\))+", m.group(2)))
        first = _cls(re.match(r"\(([0-9A-Za-z]+)\)", groups[0].group(0)).group(1))
        keep = [groups[0]]
        for g in groups[1:]:
            if _cls(re.match(r"\(([0-9A-Za-z]+)\)", g.group(0)).group(1)) != first:
                break
            keep.append(g)
        trimmed = len(keep) < len(groups)
        end = m.start(2) + keep[-1].end() if trimmed else m.end()
        yield (m.start(), end, m.group(1), [g.group(0) for g in keep],
               None if trimmed else m.group(4), None if trimmed else m.group(5),
               None if trimmed else m.group(6))


def _mask(text: str) -> str:
    """Hide the parentheses inside cross-references so the splitter ignores them."""
    out, pos = [], 0
    for a, b, *_ in _refs(text):
        out.append(text[pos:a])
        out.append(text[a:b].replace("(", "\x01").replace(")", "\x02"))
        pos = b
    out.append(text[pos:])
    return "".join(out)


def _unmask(text: str) -> str:
    return text.replace("\x01", "(").replace("\x02", ")")


def cross_refs(context: Cite, text: str) -> List[str]:
    """Every provision a passage points to, as canonical ids.

    Absolute citations ("section 911") are parsed as they stand; relative ones
    ("paragraph (6)", "subsection (a)(1)") are resolved against the context
    provision. "This section" means the context's section.
    """
    ids = []
    for _a, _b, kind, groups, of_kind, of_marks, other in _refs(text):
        depth = _DEPTH[kind]
        sec = other or context.section
        if other:
            prefix: tuple = ()
        elif of_kind:
            prefix = tuple(context.subdivisions[:_DEPTH[of_kind]]) + \
                tuple(re.findall(r"\(([0-9A-Za-z]{1,5})\)", of_marks))
        else:
            prefix = tuple(context.subdivisions[:depth])
        for group in groups:
            subs = tuple(re.findall(r"\(([0-9A-Za-z]{1,5})\)", group))
            ids.append(Cite(context.jurisdiction, context.instrument, sec,
                            prefix + subs).id)
    masked = _mask(text)
    for m in _SECLIST.finditer(masked):
        for num in re.findall(r"\d{1,4}[A-Z]{0,2}", m.group(0)):
            ids.append(Cite(context.jurisdiction, context.instrument, num).id)
    masked = _SECLIST.sub(" ", masked)
    for c in find_all(masked):
        if c.instrument == context.instrument and not c.subdivisions and \
                c.section == context.section:
            continue
        ids.append(c.id)
    seen, out = set(), []
    for i in ids:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out
