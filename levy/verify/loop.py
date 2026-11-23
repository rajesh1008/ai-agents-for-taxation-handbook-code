"""Generate, verify, revise; then gate (Chapter 36).

A draft is a JSON object: {"answer": ..., "claims": [{"sentence",
"cite", "quote"}]}. Each claim passes three checks in order, cheapest
first:

  1. resolve: the citation resolves to held text (resolver.py);
  2. quote: the quoted words are in that text (six words or more);
  3. entail: the v2 judge says the text supports the sentence.

A failed draft goes back once or twice with the failures listed. The
model may fix a citation, drop a claim or answer "unknown". After the
last round the gate drops every failing claim; a draft left with no
passing claim is an abstention. Nothing unverified leaves.
"""
import json
import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from levy.research.verify import quote_in
from . import entail
from .resolver import resolve


def parse(text: str) -> dict:
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        d = {}
    claims = [c for c in d.get("claims", []) or [] if isinstance(c, dict)]
    return {"answer": str(d.get("answer", "") or ""), "claims": claims}


@dataclass
class ClaimCheck:
    sentence: str
    cite: str
    status: str
    quote_ok: bool = False
    verdict: str = ""
    passed: bool = False

    def reason(self) -> str:
        if self.status != "RESOLVED":
            return {"NOT_HELD": "the firm holds no text for this citation; "
                    "cite one of the authorities provided or drop it",
                    "NO_SUCH_PINPOINT": "that pinpoint does not exist in "
                    "the held text",
                    "WRONG_EDITION": "that edition is not the one held",
                    "WRONG_REPORTER": "the bulletin page cited is not "
                    "where the held document was published",
                    "UNPARSED": "not recognisable as a citation"
                    }[self.status]
        if not self.quote_ok:
            return "the quote is not in the cited text"
        return f"the cited text does not support the sentence " \
               f"({self.verdict})"


def check(draft: dict, judge: Callable[[str, str], dict]) -> List[ClaimCheck]:
    out = []
    for c in draft["claims"]:
        sent, cite = str(c.get("sentence", "")), str(c.get("cite", ""))
        r = resolve(cite)
        cc = ClaimCheck(sent, cite, r.status)
        if r.ok:
            cc.quote_ok = quote_in(str(c.get("quote", "")), [r.text])
            if cc.quote_ok:
                j = judge(sent, r.text)
                cc.verdict = j["verdict"]
                cc.passed = j["accepted"]
        out.append(cc)
    return out


def feedback(checks: List[ClaimCheck]) -> str:
    lines = [f"Claim {i + 1} ({c.cite!r}): {c.reason()}."
             for i, c in enumerate(checks) if not c.passed]
    return "\n".join(lines)


@dataclass
class Run:
    rounds: List[dict] = field(default_factory=list)
    final: Optional[dict] = None
    abstained: bool = False


def run(generate: Callable[[Optional[str], Optional[str]], str],
        judge: Callable[[str, str], dict], max_revisions: int = 2) -> Run:
    """generate(previous_text, feedback) -> model text."""
    out, prev, fb = Run(), None, None
    for rnd in range(max_revisions + 1):
        text = generate(prev, fb)
        draft = parse(text)
        checks = check(draft, judge)
        out.rounds.append({"text": text, "draft": draft,
                           "checks": [c.__dict__ for c in checks]})
        if draft["claims"] and all(c.passed for c in checks):
            break
        if draft["answer"].strip().lower().startswith("unknown"):
            break
        prev, fb = text, feedback(checks) or \
            "Every answer needs at least one claim with a citation."
    last = out.rounds[-1]
    kept = [c for c, cc in zip(last["draft"]["claims"], last["checks"])
            if cc["passed"]]
    out.abstained = not kept or \
        last["draft"]["answer"].strip().lower().startswith("unknown")
    out.final = {"answer": "unknown" if out.abstained else
                 last["draft"]["answer"], "claims": kept}
    return out
