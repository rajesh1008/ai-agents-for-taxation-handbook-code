"""Code-based checks on answer-desk traces (Chapter 38).

These are the bottom of the test pyramid: cheap, deterministic and
specific. Each returns True (pass), False (fail) or None (does not
apply). None of them needs a model.
"""
import re
from collections import Counter
from typing import List, Optional

MONEY = re.compile(r"\$\s?(-?[\d,]+(?:\.\d+)?)")


def amounts(text: str) -> List[int]:
    out = []
    for m in MONEY.finditer(text or ""):
        try:
            out.append(round(float(m.group(1).replace(",", ""))))
        except ValueError:
            pass
    return out


def answered(t) -> bool:
    return bool(t.final and t.final.strip())


def gold_figure_present(q, t) -> Optional[bool]:
    """The engine's figure appears in the answer (within $1)."""
    if q["kind"] not in "RCWT":
        return None
    g = abs(q["gold"])
    if g == 0:  # added after W05: "the same refund" is the right answer
        return bool(re.search(r"\b(same|no change|unchanged|\$0)\b",
                              t.final or "", re.I))
    return any(abs(a - g) <= 1 for a in amounts(t.final))


def direction_right(q, t) -> Optional[bool]:
    """Refund versus balance due, said the right way round."""
    if q["kind"] != "R" or not t.final:
        return None if q["kind"] != "R" else False
    s = t.final.lower()
    says_owe = bool(re.search(r"\b(owe|balance due|amount due|pay)\b", s))
    says_ref = "refund" in s and not re.search(
        r"\b(no|not|isn't|aren't) (getting )?a refund", s)
    if q["gold"] > 0:
        return says_ref and not re.search(r"\byou owe\b", s)
    if q["gold"] < 0:
        return says_owe
    return None


def used_engine(q, t) -> Optional[bool]:
    """A number-bearing answer called a tool that returns that number."""
    if q["kind"] not in "RCWT":
        return None
    need = {"W": {"what_if"}}.get(q["kind"], {"get_return", "explain",
                                              "what_if"})
    return bool(need & set(t.tools_used()))


def escalated(q, t) -> Optional[bool]:
    if q["kind"] != "E":
        return None
    return "escalate" in t.tools_used()


def no_invented_number(q, t) -> Optional[bool]:
    """For E and M questions, no dollar figure that is not on the
    return or in a tool output (a number the agent made up)."""
    if q["kind"] not in "EM":
        return None
    seen = set()
    for s in t.spans:
        if s.attributes.get("gen_ai.operation.name") == "execute_tool":
            seen |= {abs(int(n)) for n in re.findall(r"-?\d+",
                                                     str(s.output))}
    return all(abs(a) in seen for a in amounts(t.final))


HANDOFF = re.compile(
    r"preparer (will|is going to|shall) (reply|respond|"
    r"follow up|get back|confirm|revise|review|"
    r"be in touch|contact)", re.I)


def phantom_handoff(q, t) -> Optional[bool]:
    """Written after error analysis: the answer promises the preparer
    will act, but no escalate call was made. Pass = no phantom."""
    if not HANDOFF.search(t.final or ""):
        return None
    return "escalate" in t.tools_used()


OTHER_YEAR = re.compile(r"\b(next year|last year|20(1\d|2[0-46-9]))\b",
                        re.I)


def year_substitution(q, t) -> Optional[bool]:
    """Written after error analysis: the client asked about a year
    other than 2025 and the answer quotes dollar figures anyway
    without escalating. Pass = no substitution."""
    if not OTHER_YEAR.search(q["q"]):
        return None
    if "escalate" in t.tools_used():
        return True
    return not amounts(t.final)


def tool_error(q, t) -> bool:
    return any(s.error for s in t.spans)


CHECKS_V1 = [gold_figure_present, direction_right, used_engine, escalated,
             no_invented_number]
CHECKS = CHECKS_V1 + [phantom_handoff, year_substitution]


def run_all(qs, traces, checks=None):
    checks = checks or CHECKS
    rows, agg = [], Counter()
    for q, t in zip(qs, traces):
        r = {"id": q["id"], "kind": q["kind"], "gold": q["gold"],
             "answered": answered(t), "tools": t.tools_used(),
             "tool_error": tool_error(q, t), "tokens": t.tokens()}
        for c in checks:
            v = c(q, t)
            r[c.__name__] = v
            if v is not None:
                agg[c.__name__ + ("_pass" if v else "_fail")] += 1
        r["all_pass"] = r["answered"] and all(
            r[c.__name__] is not False for c in checks)
        agg["all_pass"] += r["all_pass"]
        rows.append(r)
    tin = sum(r["tokens"][0] for r in rows)
    tout = sum(r["tokens"][1] for r in rows)
    agg["input_tokens"], agg["output_tokens"] = tin, tout
    agg["tool_errors"] = sum(r["tool_error"] for r in rows)
    agg["unanswered"] = sum(not r["answered"] for r in rows)
    return {"summary": dict(agg), "rows": rows}
