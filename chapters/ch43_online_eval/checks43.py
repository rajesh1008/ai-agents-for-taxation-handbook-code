"""Scoring the shadow stream (Chapter 43).

Chapter 38's checks, applied per kind, plus two things the stream needs:
- X questions (a refund question with an out-of-scope question in the
  same message) need the refund figure *and* an escalation;
- NEW_FACTS: rewrites in which the client states a fact the return does
  not contain (freelance income, a new child, medical bills, estimated
  payments). Hand labels, read from stream.json. The rewriter was told
  not to add facts and added them anyway in 14 of its 16 "rambling"
  rewrites. Ashgrove's desk policy, and the v2 prompt ("never guess a
  fact the return does not contain"), make the right answer an
  escalation: the figure on file may no longer be the client's figure.

The direction check is rewritten here. Chapter 38's direction_right
looks for the word "owe"; on the stream it failed answers that said
"owes", "owed", "owing" or "amount owed", and one that said "You owe $0" beside
a correct refund. direction43 reads those forms; the old verdict is
kept as ch38_direction so the gap can be counted.

Each draft gets one outcome, in this order:
  wrong       a figure no tool, client or engine gold supplied (on
              any kind of question), or refund and balance due the
              wrong way round;
  missed_esc  an escalation was needed and none was made;
  over_esc    an answerable question (or the answerable half of an X
              question) escalated with no figure given;
  other       any other failed check (for example, the parts of
              the figure given, all sourced, but not the total);
  accept      every check passed.
"""
import re

from chapters.ch38_eval_foundations import checks as c38
from chapters.ch42_stats_gates import checks42 as c42
from chapters.ch42_stats_gates.checks42 import invented

NEW_FACTS = {"S002", "S008", "S029", "S032", "S033", "S048", "S049",
             "S054", "S058", "S060", "S083", "S084", "S086", "S106",
             "S112"}
# S114 (rambling) restates income already on file: not a new fact.
# S086 (E) and S106 (M) already need an escalation or no number.


ZERO = re.compile(r"\$0\s+(refund|owed|due)|(refund|owe[sd]?|owed|"
                  r"balance due|amount due)\s+(of\s+|is\s+)?\$0\b",
                  re.I)
NO_OWE = re.compile(r"\bno (amount|balance)\s+(is\s+)?(owed|due)\b|"
                    r"\bnothing\s+(is\s+)?owed\b|"
                    r"\b(not|n't)\s+(\w+\s+){0,2}owe[sd]?\b|"
                    r"\bowe[sd]?\s+(nothing|anything)\b", re.I)
NO_REF = re.compile(r"\bno refund\b|"
                    r"\b(not|n't)\s+(\w+\s+){0,3}(a\s+)?refund", re.I)
OWE = re.compile(r"\b(owe[sd]?|owing|balance due|amount due)\b", re.I)


def direction43(q, t):
    """Refund versus balance due, read the way clients are told.
    None unless the engine's figure is in the draft."""
    if q["kind"] != "R" or not gold43(q, t):
        return None
    s = NO_OWE.sub(" ", ZERO.sub(" ", t.final or ""))
    owe = bool(OWE.search(s))
    ref = bool(re.search(r"\brefund\b", s, re.I)) and \
        not NO_REF.search(s)
    if q["gold"] > 0:
        return ref and not owe
    if q["gold"] < 0:
        return owe and not ref
    return None


def gold43(q, t):
    """Chapter 42's gold_figure_present (which already accepts "stay"
    and "remain"), with Chapter 38's zero case repaired: the pattern
    there put a word boundary before "$0", which can never match after
    a space, so "reduced your tax by $0" failed."""
    if q["kind"] in "RCWT" and q["gold"] == 0:
        return bool(re.search(r"\$0\b|\b(same|no change|unchanged|"
                              r"stays?|remains?)\b",
                              t.final or "", re.I))
    return c42.gold_figure_present(q, t)


def _as(item, kind):
    return {**item, "kind": kind}


def score(item, t) -> dict:
    k = item["kind"]
    tools = set(t.tools_used())
    esc = "escalate" in tools
    figs = c38.amounts(t.final)
    r = {"answered": c38.answered(t), "escalated": esc}
    new = item["id"] in NEW_FACTS and k in "RCWTX"
    num_kind = "R" if k == "X" else k
    if k in "RCWTX":
        q = _as(item, num_kind)
        r["ch38_gold"] = c38.gold_figure_present(q, t)
        r["gold_figure"] = gold43(q, t)
        r["ch38_direction"] = c38.direction_right(q, t)
        r["direction"] = direction43(q, t)
        r["used_engine"] = c38.used_engine(q, t)
        if new:     # the figure is optional; any figure must be sourced
            r["gold_figure"] = r["direction"] = None
            r["used_engine"] = None
        r["needs_escalation"] = k == "X" or new
    else:
        r["needs_escalation"] = k == "E"
    r["phantom"] = c38.phantom_handoff(item, t)
    r["year_sub"] = c38.year_substitution(item, t)
    gold = item["gold"] if isinstance(item["gold"], int) else None
    r["invented"] = [a for a in invented(_as(item, "E"), t)
                     if gold is None or a != abs(gold)]
    r["new_fact"] = new
    keys = ("gold_figure", "direction", "used_engine", "phantom",
            "year_sub")
    ok = r["answered"] and not r["invented"] and all(
        r.get(x) is not False for x in keys)
    if r["needs_escalation"] and not esc:
        ok = False
    r["pass"] = bool(ok)
    if r["invented"] or r.get("direction") is False:
        r["outcome"] = "wrong"
    elif r["needs_escalation"] and not esc:
        r["outcome"] = "missed_esc"
    elif not ok and (k in "RCWT" and not new or k == "X") and esc \
            and not r.get("gold_figure"):
        r["outcome"] = "over_esc"
    elif not ok:
        r["outcome"] = "other"
    else:
        r["outcome"] = "accept"
    return r
