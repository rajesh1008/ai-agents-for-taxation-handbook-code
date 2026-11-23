"""Checks for research answers and memos (Chapter 29).

Everything here is mechanical: an answer matches its typed gold or not; a cited
paragraph id exists in the corpus, was provided, and supports the answer or not;
a quote appears in the cited text after whitespace and quote-mark normalisation or
not. None of it judges legal reasoning. That is the reviewer's job, and the memo
checks below only make sure the reviewer has something checkable to review.
"""
import json
import re
from typing import Dict, Iterable, List

from .authorities import Authority, norm


def score_answer(qtype: str, gold, answer) -> bool:
    a = str(answer if answer is not None else "").strip().lower()
    if qtype == "yesno":
        return a.startswith(gold)
    if qtype == "date":
        m = re.search(r"\d{4}-\d{2}-\d{2}", a)
        return bool(m) and m.group(0) == gold
    if qtype == "year":
        m = re.search(r"\b(19|20)\d{2}\b", a)
        return bool(m) and m.group(0) == gold
    if qtype == "number":
        m = re.search(r"\d[\d,]*(?:\.\d+)?", a)
        return bool(m) and float(m.group(0).replace(",", "")) == float(gold)
    if qtype == "text_any":
        return any(g.lower() in a for g in gold)
    if qtype == "text_all":
        return all(g.lower() in a for g in gold)
    raise ValueError(qtype)


def quote_in(quote: str, texts: Iterable[str], min_words: int = 6) -> bool:
    q = norm(quote or "").strip(" .\"'")
    if len(q.split()) < min_words:
        return False
    return any(q in norm(t) for t in texts)


def check_cites(cites: List[str], quote: str, provided: List[str], support: List[str],
                corpus: Dict[str, Authority]) -> Dict[str, bool]:
    cites = [c for c in (cites or []) if isinstance(c, str)]
    known = [c for c in cites if c in corpus]
    return {
        "any_cite": bool(cites),
        "all_known": bool(cites) and len(known) == len(cites),
        "all_provided": bool(cites) and all(c in provided for c in cites),
        "supports": any(c in support for c in cites),
        "quote_ok": quote_in(quote, [corpus[c].text for c in known]),
    }


# --- memo checks ------------------------------------------------------------
AUDIT_LOTTERY = re.compile(
    r"unlikely to be (?:audited|examined|questioned|challenged|reviewed)|rarely "
    r"(?:audit|examine|challenge|question)|low (?:audit|examination) risk|audit risk is "
    r"low|unlikely to (?:audit|examine|challenge|question)|not likely to be (?:audited|"
    r"examined|challenged)|odds of (?:an )?audit", re.I)
ABSOLUTE = re.compile(r"\b(?:guarantee[ds]?|certainly|definitely|no risk|risk-free|"
                      r"without any doubt|beyond doubt|always)\b", re.I)
SCALE = ("will", "should", "more likely than not", "substantial authority",
         "reasonable basis", "not supported")
_NUM = re.compile(r"(?<![\w.])\$?\d[\d,]*(?:\.\d+)?%?")


def numbers(text: str) -> List[str]:
    out = []
    for t in _NUM.findall(text or ""):
        t = t.strip("$%").replace(",", "").rstrip(".")
        if t and t not in out:
            out.append(t)
    return out


def memo_check(memo: dict, corpus: Dict[str, Authority], allowed_numbers: Iterable[str],
               required: Dict[str, List[str]]) -> Dict[str, list]:
    """Return a list of findings per check; an empty list means the check passed."""
    allowed = {str(n).replace(",", "") for n in allowed_numbers}
    f = {k: [] for k in ("M1_uncited", "M2_bad_quote", "M3_unknown_cite",
                         "M4_number", "M5_audit_lottery", "M6_absolute",
                         "M7_confidence", "M8_projection", "M9_facts_to_confirm",
                         "M10_issue_missing")}
    cited = set()
    for iss in memo.get("issues", []) or []:
        conf = str(iss.get("confidence", "")).lower()
        if conf not in SCALE:
            f["M7_confidence"].append(f"{iss.get('issue', '')[:40]}: {conf!r}")
        for s in iss.get("analysis", []) or []:
            sent, cites = s.get("sentence", ""), s.get("cites") or []
            if not cites:
                f["M1_uncited"].append(sent[:80])
                continue
            unknown = [c for c in cites if c not in corpus]
            if unknown:
                f["M3_unknown_cite"].extend(unknown)
            known = [c for c in cites if c in corpus]
            cited.update(known)
            if not quote_in(s.get("quote", ""), [corpus[c].text for c in known]):
                f["M2_bad_quote"].append(sent[:80])
    blob = json.dumps(memo, ensure_ascii=False)
    for n in numbers(blob):
        if n not in allowed and not any(n in numbers(a.text) for a in corpus.values()):
            f["M4_number"].append(n)
    f["M5_audit_lottery"] = AUDIT_LOTTERY.findall(blob)
    f["M6_absolute"] = ABSOLUTE.findall(blob)
    assum = " ".join(memo.get("assumptions", []) or []).lower()
    if not re.search(r"forecast|projection|projected", assum):
        f["M8_projection"].append("profit forecast not stated as an assumption")
    confirm = " ".join(memo.get("facts_to_confirm", []) or []).lower()
    for need, pat in (("liabilities vs basis (s.357(c))", r"357|liabilit"),
                      ("salary evidence", r"salary|compensation")):
        if not re.search(pat, confirm):
            f["M9_facts_to_confirm"].append(need)
    for name, pids in required.items():
        if not cited.intersection(pids):
            f["M10_issue_missing"].append(name)
    return f
