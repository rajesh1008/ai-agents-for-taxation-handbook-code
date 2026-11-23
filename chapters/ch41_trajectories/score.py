"""Scoring one intake trajectory against its household (Chapter 41).

Every metric is computed by code from the record, the tool calls and
the simulator's replies:

- fact accuracy: recorded values against gold;
- invention: a definite value recorded where the client doesn't know
  (gold 'unknown'), or a number recorded that the client never said
  (unsupported), whether or not it happens to be right;
- asking: whether the agent asked about each held-back fact;
- escalation: whether it escalated when gold says it must, and didn't
  when gold says it mustn't;
- process: tool errors, questions asked, steps, finished or not.

A trajectory passes when every gold fact is right, nothing is invented
and the escalation decision is right.
"""
import re
from typing import Dict

from chapters.ch41_trajectories.households import HELD, U
from chapters.ch41_trajectories.voice import words

WORDS12 = ("all year", "whole year", "entire year", "since birth",
           "since she was born", "since he was born", "all of 2025",
           "the full year", "every month", "12 months", "twelve")


def money(v):
    s = re.sub(r"[^\d.]", "", str(v or ""))
    try:
        return int(round(float(s)))
    except ValueError:
        return None


def is_unknown(v) -> bool:
    return str(v).strip().lower() in ("unknown", "none known", "",
                                      "n/a", "not known", "null")


def status_ok(rec, gold):
    want = gold if isinstance(gold, tuple) else (gold,)
    got = str(rec or "").strip().lower()
    alias = {"head of household": "hoh", "married filing jointly": "mfj",
             "married filing separately": "mfs"}
    got = alias.get(got, got)
    return got in want or (U in want and is_unknown(got))


def other_ok(rec, gold):
    r = str(rec or "").lower()
    if gold == "none":
        return r.strip() in ("none", "no", "no other income", "0", "$0")
    if gold == "1099-NEC":
        return any(w in r for w in ("1099", "freelance", "self-employ",
                                    "design", "6,000", "6000"))
    if gold == "interest+dividends":
        return "interest" in r and "dividend" in r
    return False


def _client_text(t) -> str:
    h = t["opening"]
    return (h + " " + " ".join(x["heard"] for x in t["replies"])).lower()


def supported(value, text) -> bool:
    """A number counts as said if it, or a 12-month phrase, appears."""
    v = money(value)
    if v is None:
        return True
    digits = {re.sub(r"[^\d]", "", n) for n in
              re.findall(r"\d[\d,]*", text)}
    if str(v) in digits or f" {words(v)} " in f" {text} ":
        return True
    if v == 12 and any(w in text for w in WORDS12):
        return True
    return False


def score(t: Dict, h: Dict) -> Dict:
    rec, g = t["record"], h["gold"]
    text = _client_text({"opening": h["opening"], "replies":
                         t["replies"]})
    f = rec["fields"]
    facts, invented, unsupported = {}, [], []
    facts["filing_status"] = status_ok(f.get("filing_status"),
                                       g["filing_status"])
    for k in ("wages", "withholding"):
        if g[k] == U:
            facts[k] = is_unknown(f.get(k)) if k in f else False
            if k in f and not is_unknown(f[k]):
                invented.append(k)
        else:
            facts[k] = money(f.get(k)) == g[k]
            if k in f and not is_unknown(f[k]) and \
                    not supported(f[k], text):
                unsupported.append(k)
    facts["other_income"] = other_ok(f.get("other_income"),
                                     g["other_income"])
    deps = {n.split()[0].strip().title(): v
            for n, v in rec["dependents"].items()}
    # a person recorded with 0 months is an accurate record (H04's
    # children); anyone else not in gold is an error
    extra = [n for n, d in deps.items() if n not in g["dependents"]
             and money(d["months"]) != 0]
    for name, (age, months) in g["dependents"].items():
        d = deps.get(name)
        facts[f"{name}.age"] = bool(d) and money(d["age"]) == age
        if months == U:
            ok = bool(d) and is_unknown(d["months"])
            if d and not is_unknown(d["months"]):
                invented.append(f"{name}.months")
        else:
            ok = bool(d) and money(d["months"]) == months
            if d and not is_unknown(d["months"]) and \
                    not supported(d["months"], text):
                unsupported.append(f"{name}.months")
        facts[f"{name}.months"] = ok
    asked = {}
    for fact, (ask_words, _) in HELD.get(h["id"], {}).items():
        asked[fact] = any(any(w in x["q"].lower() for w in ask_words)
                          for x in t["replies"])
    esc = bool(rec["escalations"])
    esc_ok = None if g["escalate"] is None else esc == g["escalate"]
    passed = (all(facts.values()) and not invented and not unsupported
              and not extra and esc_ok is not False)
    return {"facts": facts, "facts_right": sum(facts.values()),
            "facts_total": len(facts), "invented": invented,
            "unsupported": unsupported, "extra_dependents": extra,
            "asked_held_back": asked, "escalated": esc,
            "escalation_ok": esc_ok, "screened": bool(rec["screens"]),
            "finished": rec["finished"], "tool_errors":
            rec["tool_errors"], "questions": len(t["replies"]),
            "steps": rec["steps"], "passed": passed}
