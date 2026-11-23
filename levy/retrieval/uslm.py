"""Parse a US Code title in USLM XML (uscode.house.gov release points).

Each structural element with an identifier becomes a Provision whose id
matches levy.corpus.cite ids: /us/usc/t26/s164/b/6 -> us/irc/164/b/6.
Notes, source credits and amendment histories are kept apart from the
operative text, because they are not the law (26 USC 7806(b)), although
effective-date notes are where the dates live (Chapter 14).
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

NS = "{http://xml.house.gov/schemas/uslm/1.0}"
LEVELS = ["section", "subsection", "paragraph", "subparagraph", "clause",
          "subclause", "item", "subitem"]
TEXT_TAGS = {"chapeau", "content", "continuation", "text"}


@dataclass
class Provision:
    id: str
    level: str
    num: str
    heading: str
    own_text: str                  # chapeau + content (before children)
    parent: str | None
    children: list = field(default_factory=list)
    refs: list = field(default_factory=list)       # cited provision ids
    section_heading: str = ""
    tail_text: str = ""            # continuation (after children)


def to_id(identifier: str) -> str | None:
    m = re.match(r"/us/usc/t26/s([0-9A-Za-z\-]+)((?:/[0-9A-Za-z]+)*)$",
                 identifier or "")
    if not m:
        return None
    return "us/irc/" + m.group(1) + m.group(2)


def _itertext(el):
    """itertext without footnote markers and footnote bodies."""
    tag = el.tag.replace(NS, "")
    skip = (tag == "note" and el.get("type") == "footnote") or (
        tag == "ref" and el.get("class") == "footnoteRef")
    if not skip and el.text:
        yield el.text
    if not skip:
        for ch in el:
            yield from _itertext(ch)
    if el.tail:
        yield el.tail


def _text(el) -> str:
    parts = [el.text or ""]
    for ch in el:
        parts.extend(_itertext(ch))
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def _refs(el) -> list:
    out = []
    for r in el.iter(NS + "ref"):
        i = to_id(r.get("href", ""))
        if i:
            out.append(i)
    return out


def parse(path: str):
    """Yield provisions in document order. Repealed sections whose text is
    only a status line are kept with empty text and marked by heading."""
    provs = {}
    tree = ET.parse(path)
    for sec in tree.getroot().iter(NS + "section"):
        sid = to_id(sec.get("identifier", ""))
        if not sid or sid.count("/") != 2:
            continue
        _walk(sec, None, provs, "")
    return provs


def _walk(el, parent, provs, sec_heading):
    tag = el.tag.replace(NS, "")
    pid = to_id(el.get("identifier", ""))
    if tag not in LEVELS or not pid:
        return
    num_el = el.find(NS + "num")
    head_el = el.find(NS + "heading")
    heading = _text(head_el) if head_el is not None else ""
    if tag == "section":
        sec_heading = heading
    parts, tail, refs = [], [], []
    for ch in el:
        ctag = ch.tag.replace(NS, "")
        if ctag in TEXT_TAGS:
            (tail if ctag == "continuation" else parts).append(_text(ch))
            refs += _refs(ch)
    p = Provision(pid, tag, num_el.get("value", "") if num_el is not None else "",
                  heading, " ".join(x for x in parts if x), parent,
                  refs=refs, section_heading=sec_heading,
                  tail_text=" ".join(x for x in tail if x))
    provs[pid] = p
    if parent:
        provs[parent].children.append(pid)
    for ch in el:
        _walk(ch, pid, provs, sec_heading)


def full_text(provs, pid) -> str:
    """The provision's text with all of its descendants, in order, each
    child prefixed by its number."""
    p = provs[pid]
    out = [p.own_text] if p.own_text else []
    for c in p.children:
        cp = provs[c]
        head = f"({cp.num})" + (f" {cp.heading}" if cp.heading else "")
        out.append(head + " " + full_text(provs, c))
    if p.tail_text:
        out.append(p.tail_text)
    return " ".join(out)


def path_heading(provs, pid) -> str:
    """'Sec. 164 Taxes > (b) Definitions and special rules > (6) ...'"""
    chain = []
    while pid:
        p = provs[pid]
        label = (f"Sec. {p.num}" if p.level == "section" else f"({p.num})")
        chain.append(label + (f" {p.heading}" if p.heading else ""))
        pid = p.parent
    return " > ".join(reversed(chain))
