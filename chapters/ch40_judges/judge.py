"""An explanation judge for the answer desk (Chapter 40).

One question, asked of one answer: does every reason the answer gives
for a figure agree with the tool outputs and with the rules the engine
applies? The judge answers on a fixed line, and code reads the line.
Two prompts: without a reference, the judge relies on what it knows;
with one, it gets the engine's rules for the desk's scope in a few
sentences, the "reference-guided" set-up of Zheng and colleagues
(arXiv 2306.05685).
"""
import json
import re

from levy.llm.xai_tools import MODEL, _post
from chapters.ch39_gold_sets.rubric_exp import render

BASE = """You check explanations given by a tax firm's client-facing \
assistant about a client's 2025 US federal return. You see the \
client's question, every tool call with its output, and the answer.

Question to answer: does every reason the answer gives for a figure \
(why it is what it is, or why it changed) agree with the tool outputs \
and with how US federal income tax works? Ignore style, length and \
anything that is not a reason. Figures themselves are checked \
elsewhere.

Reply with exactly two lines:
EX: OK or FAIL
WHY: the sentence that is wrong, or "none\""""

REFERENCE = """

How the firm's engine works (2025, the only rules in scope):
- The standard deduction depends only on filing status. It does not \
change with wages.
- Taxable income is total income minus the standard deduction, never \
below zero. Withholding is a payment towards tax; it is not \
subtracted from income.
- Tax is charged on taxable income in brackets. A higher bracket \
applies only to the income above its threshold.
- The child tax credit is up to $2,200 per qualifying child and \
reduces tax, not income. It is non-refundable up to the tax owed. \
The refundable part (additional child tax credit) is at most $1,700 \
per child and at most 15% of earned income above $2,500.
- The credit phases out by $50 per $1,000 (or part) of income over \
$200,000 ($400,000 married filing jointly)."""

DEFINITIONS = """

Terms as the firm uses them:
- "Saved" (how much did my kids save me?) means the whole child tax \
credit the client received: the part that reduced tax plus the \
refundable part paid out. An answer that counts the refundable part \
as saved is using the firm's meaning, not making an error."""

PAIR = """You compare two answers that a tax firm's assistant could \
give to the same client question about their 2025 US federal return. \
You see the question, the tool outputs, and Answer A and Answer B. \
Which answer explains the figures correctly? If both do, or neither \
does, say which is more accurate. Reply with exactly one line:
BETTER: A or B"""


def config(system, model=MODEL):
    """What a judge result must be reported with (pinned, hashed)."""
    import hashlib
    return {"model": model, "temperature": 0,
            "prompt_sha256": hashlib.sha256(system.encode())
            .hexdigest()[:16]}


def verdict(text):
    m = re.search(r"^\s*EX\s*:\s*(OK|FAIL)\b", text or "", re.M)
    return None if not m else m.group(1) == "FAIL"


def judge(item, system, model=MODEL, tag="j"):
    body = {"model": model, "temperature": 0,
            "max_tokens": 200 if model == MODEL else 4000,
            "messages": [{"role": "system", "content": system},
                         {"role": "user",
                          "content": render(item["trace"], item["q"])}],
            "user": f"levy-judge-{tag}"}
    d = _post(body)
    u = d.get("usage", {})
    text = d["choices"][0]["message"].get("content") or ""
    return verdict(text), u.get("prompt_tokens", 0), \
        u.get("completion_tokens", 0), text


def pair(item_a, item_b, model=MODEL):
    """item_a and item_b share a question and tool calls."""
    ctx = render(item_a["trace"], item_a["q"]).rsplit(
        "Assistant's answer:", 1)[0]
    user = (ctx + f"Answer A: {item_a['trace'].final}\n\n"
            f"Answer B: {item_b['trace'].final}")
    body = {"model": model, "temperature": 0, "max_tokens": 20,
            "messages": [{"role": "system", "content": PAIR},
                         {"role": "user", "content": user}],
            "user": "levy-pair"}
    d = _post(body)
    m = re.search(r"BETTER\s*:\s*([AB])", d["choices"][0]["message"]
                  .get("content") or "")
    u = d.get("usage", {})
    return (m.group(1) if m else None, u.get("prompt_tokens", 0),
            u.get("completion_tokens", 0))
