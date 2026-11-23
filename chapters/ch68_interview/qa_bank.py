"""The book's interview questions, collected from the manuscript.

Every chapter ends with Interview Questions and Answers: a question in
bold, a strong answer, and a line beginning "A weak answer:". This
module parses them into records (chapter, number, question, strong,
weak), for the screening-judge experiment and for Appendix J.
"""
from __future__ import annotations

import re
from pathlib import Path

MS = Path(__file__).resolve().parents[3] / "manuscript"
Q = re.compile(r"^\*\*Q?(\d+)\.\s*(.+?)\*\*\s*$")
W = re.compile(r"\*A weak answer:?\*:?\s*(.+)$")
HEAD = re.compile(r"^## Interview (Questions and Answers|questions)\s*$",
                  re.M | re.I)


def chapter_files():
    return sorted(p for p in MS.glob("ch[0-9][0-9]_*.md"))


def parse(path):
    text = path.read_text()
    m = HEAD.search(text)
    if not m:
        return []
    body = text[m.end():]
    nxt = re.search(r"^## ", body, re.M)
    body = body[:nxt.start()] if nxt else body
    out, cur = [], None
    for line in body.splitlines():
        line = line.strip()
        q = Q.match(line)
        if q:
            cur = {"chapter": int(path.name[2:4]), "n": int(q.group(1)),
                   "question": q.group(2).strip(), "strong": [],
                   "weak": None}
            out.append(cur)
            continue
        if not cur or not line or line.startswith("#"):
            continue
        w = W.search(line)
        if w:
            before = line[:w.start()].strip()
            if before:
                cur["strong"].append(before)
            cur["weak"] = w.group(1).strip()
        else:
            cur["strong"].append(line)
    for r in out:
        r["strong"] = " ".join(r["strong"])
    return [r for r in out if r["strong"] and r["weak"]]


def bank():
    rows = []
    for p in chapter_files():
        rows += parse(p)
    return rows


if __name__ == "__main__":
    b = bank()
    by = {}
    for r in b:
        by[r["chapter"]] = by.get(r["chapter"], 0) + 1
    print(len(b), "questions in", len(by), "chapters")
    print(sorted(set(range(1, 68)) - set(by)))
