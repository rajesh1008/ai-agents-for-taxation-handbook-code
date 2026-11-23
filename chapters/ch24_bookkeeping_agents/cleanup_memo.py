"""The cleanup diagnosis agent's memo. levy.close.cleanup.diagnose finds the
problems in Casa Reyes Taqueria's books (Chapter 7) with no model. A model then
writes the cover memo for three readers, free or grounded, and
levy.bookkeeping.evidence.check_numbers lists every figure in the memo that the
findings do not contain. xAI grok-4.20-0309-non-reasoning, t0, cached.

    python -m chapters.ch24_bookkeeping_agents.cleanup_memo
"""
import json
import os
from pathlib import Path

from chapters.ch07_close.casa_reyes import MONTHS, load
from levy.bookkeeping.evidence import _norm, check_numbers
from levy.close.cleanup import diagnose
from levy.llm.client import LLM

HERE = Path(__file__).parent
READERS = {"owner": "the restaurant's owner, who is not an accountant",
           "reviewer": "the CPA who will review the cleanup",
           "lender": "the owner's bank, which asked why the books are being redone"}
SYS = "You write short memos for a small accounting firm. Plain English, no headings, under 200 words."


def main():
    bank, books, _ = load()
    findings = diagnose(books, bank, MONTHS)
    facts = [dict(code=f.code, title=f.title, amount=f"{f.amount:.2f}", count=f.count, tax_effect=f.tax_effect)
             for f in findings]
    allowed = {_norm(x) for f in facts for x in (f["amount"], str(f["count"]))}
    allowed |= {_norm(str(len(MONTHS))), _norm(str(len(findings)))}
    ignore = ["2025", "2026"]
    llm = LLM(backend=os.environ.get("LEVY_BACKEND", "xai"), temperature=0.0, max_tokens=500)
    rows = []
    summary_text = "; ".join(f"{f['title']}: {f['count']} items, {f['amount']}" for f in facts)
    for reader, who in READERS.items():
        free = llm.complete(SYS, f"Write a memo to {who} explaining what our diagnosis of Casa Reyes Taqueria's "
                                 f"books found and what the cleanup will involve. Diagnosis: {summary_text}. "
                                 "Include the dollar sizes and the likely tax effect.").text
        grounded = llm.complete(SYS, f"Write a memo to {who} explaining what our diagnosis of Casa Reyes "
                                     "Taqueria's books found and what the cleanup will involve. Use only these "
                                     "findings and only the figures in them; cite each finding's code in brackets; "
                                     "do not estimate any figure that is not given.\n"
                                     + json.dumps(facts, indent=1)).text
        for cond, text in (("free", free), ("grounded", grounded)):
            bad = check_numbers(text, allowed, ignore)
            rows.append(dict(reader=reader, cond=cond, unsupported=bad, text=text))
            print(reader, cond, len(bad), bad)
    summary = {c: dict(memos=sum(r["cond"] == c for r in rows),
                       memos_with_unsupported=sum(bool(r["unsupported"]) for r in rows if r["cond"] == c),
                       unsupported_figures=sum(len(r["unsupported"]) for r in rows if r["cond"] == c))
               for c in ("free", "grounded")}
    (HERE / "cleanup_memo_results.json").write_text(json.dumps(dict(
        model="grok-4.20-0309-non-reasoning", findings=facts, summary=summary, rows=rows), indent=1))
    print(json.dumps(summary), json.dumps(facts, indent=0)[:900])


if __name__ == "__main__":
    main()
