"""Pinpoint outlines parsed from saved source text (Chapter 36).

A US statute or regulation nests its paragraphs as (a), (1), (A), (i).
Circular 230 skips a level: 10.37(a)(2)(vi) goes from a digit straight
to a roman numeral. So the level of a marker is set by its type and the
stack is popped until the parent's type ranks lower. The Code nests
(a)(1)(A)(i) and the regulations (a)(1)(i)(A), so the ranks are passed
in: CODE or CFR. A lowercase marker
that is a valid roman numeral is read as roman when it continues a
roman run or opens one under a digit or capital.

Revenue procedures number by section: "SECTION 4.", ".01", "(1)",
written here as ("4.01", "1").
"""
import re
from typing import Dict, List, Optional, Tuple

Key = Tuple[str, ...]
ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x",
         "xi", "xii", "xiii", "xiv", "xv"]
CODE = {"letter": 1, "digit": 2, "upper": 3, "roman": 4,
        "example": 5, "roman2": 6}                                         # IRC
CFR = {"letter": 1, "digit": 2, "roman": 3, "upper": 4,
       "example": 5, "roman2": 6}                                          # Treas. Reg.
_EX = re.compile(r"^\s*Example\s+(\d+)\.")
_MARK = re.compile(r"^\s*\(\s*([0-9]+|[a-z]{1,4}|[A-Z]{1,2})\s*\)\s*(.*)$")


def _kind(tok: str, stack: List[Tuple[str, str]]) -> str:
    if tok.isdigit():
        return "digit"
    if tok.isupper():
        return "upper"
    if tok in ROMAN:
        top_kind, top_tok = stack[-1] if stack else (None, None)
        romanish = top_kind in ("roman", "roman2")
        if romanish and top_tok in ROMAN and \
                ROMAN.index(tok) == ROMAN.index(top_tok) + 1:
            return top_kind
        if tok == "i" and (romanish or top_kind == "example"):
            return "roman2"     # (vi) Examples. (i) ... is a child
        letter = next((t for k, t in stack if k == "letter"), None)
        next_letter = bool(letter) and len(tok) == 1 and \
            ord(tok) == ord(letter) + 1
        if top_kind in ("digit", "upper") and not next_letter:
            return "roman"      # under a digit, (v) is five, not a letter
        for k, t in reversed(stack):
            if k in ("roman", "roman2") and t in ROMAN and \
                    ROMAN.index(tok) == ROMAN.index(t) + 1:
                return k
    return "letter"


def statute(text: str, rank=CODE) -> Dict[Key, str]:
    """Map each pinpoint to its text, descendants included."""
    nodes: List[Tuple[Key, int]] = []   # (key, line index)
    lines = text.splitlines()
    stack: List[Tuple[str, str]] = []
    for i, line in enumerate(lines):
        m, ex = _MARK.match(line), _EX.match(line)
        if ex:
            tok, kind = f"Example {ex.group(1)}", "example"
        elif m:
            tok = m.group(1)
            kind = _kind(tok, stack)
        else:
            continue
        while stack and rank[stack[-1][0]] >= rank[kind]:
            stack.pop()
        stack.append((kind, tok))
        nodes.append((tuple(t for _k, t in stack), i))
    return _texts(nodes, lines)


def revproc(text: str, section: Optional[str] = None) -> Dict[Key, str]:
    nodes, lines, sec, sub = [], text.splitlines(), section, None
    for i, line in enumerate(lines):
        s = line.strip()
        m = re.match(r"SECTION\s+(\d+)\.", s)
        if m:
            sec, sub = m.group(1), None
            nodes.append(((sec,), i))
            continue
        m = re.match(r"\.(\d{2})\b", s)
        if m and sec:
            sub = f"{sec}.{m.group(1)}"
            nodes.append(((sub,), i))
            continue
        m = re.match(r"\((\d+)\)\s", s)
        if m and sub:
            nodes.append(((sub, m.group(1)), i))
    return _texts(nodes, lines)


class DuplicatePinpoint(ValueError):
    pass


def _texts(nodes, lines) -> Dict[Key, str]:
    seen = [k for k, _i in nodes]
    dup = {k for k in seen if seen.count(k) > 1}
    if dup:
        raise DuplicatePinpoint(sorted(dup))
    out = {}
    for n, (key, start) in enumerate(nodes):
        end = len(lines)
        for key2, i2 in nodes[n + 1:]:
            if key2[:len(key)] != key:
                end = i2
                break
        out[key] = " ".join(" ".join(lines[start:end]).split())
    return out
