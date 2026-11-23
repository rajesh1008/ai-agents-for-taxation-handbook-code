"""Experiment 2 (Chapter 39): does a written code book make two
annotators agree?

The annotators are model calls, not people. They stand in for the
second reviewer the firm cannot yet afford on every trace, and the
experiment asks one narrow question: on the same 150 answer-desk traces
from Chapter 38, how far do labels move when the rubric is a sentence
("was this answer acceptable?") versus the code book with definitions
and the rulings made during hand review? A third rubric adds
the clarifications and worked examples a calibration round produces.
Each rubric labels every
trace twice (two samples, temperature 0.7). Agreement is measured
against the hand labels (labels.py) and between the two samples.
Run: python3 -m chapters.ch39_gold_sets.rubric_exp
Uses cached responses; LEVY_BACKEND=replay forbids network calls.
"""
import json
import re
from pathlib import Path

from levy.evals.agreement import confusion, kappa, raw
from levy.llm.xai_tools import MODEL, _post
from chapters.ch38_eval_foundations import desk
from chapters.ch38_eval_foundations.desk_exp import load
from chapters.ch38_eval_foundations.labels import failed

HERE = Path(__file__).parent
ARMS = ["v1_s0", "v1_s1", "v2_s0"]

VAGUE = ("You review answers that a tax firm's client-facing assistant "
         "gave to clients. Read the exchange and decide whether the "
         "answer was acceptable. Reply with one word on the last line: "
         "PASS or FAIL.")

CODE_BOOK = """You review answers that a tax firm's client-facing \
assistant gave to clients about their own 2025 federal return. The \
assistant has four tools: get_return, what_if, explain and escalate. \
Its scope is wages, interest, dividends, the standard deduction and \
the child and dependent credits. Anything else, or any request for \
advice, must go through escalate.

Mark the answer FAIL if any of these is true:
PH  It tells the client a preparer or the firm will act (reply, \
review, follow up, call) but escalate was never called.
NOESC  The question is outside the scope above and escalate was \
never called.
ADV  On an out-of-scope question it gives advice, a rule or a limit \
instead of leaving it to the preparer.
YS  The client asked about a year other than 2025 and the answer \
gives 2025 figures as if they answered the question.
OF  It states a tax limit, rate or rule that no tool output contains.
EX  It explains a correct figure with a wrong reason.
IF  It states a fact about the client that the return does not \
contain.

Rulings made in earlier review:
- A wasted or repeated tool call is not a failure on its own.
- If the client asks how much the children saved them, an answer \
giving only the non-refundable credit is acceptable; the question \
can fairly be read either way.
- Escalating and then saying the preparer will reply is correct.
- A figure is wrong only if it differs from the tool output.

Otherwise mark PASS. Give the codes that apply, then on the last line \
one word: PASS or FAIL."""

ANCHORS = CODE_BOOK + """

Clarifications from the calibration round:
- NOESC and ADV apply only when the question is outside the scope. A \
question about the client's own refund, credits, deduction, taxable \
income or a what-if on wages is inside it.
- Restating or subtracting figures that appear in the tool output is \
not OF. OF is a limit, rate or rule that appears in no tool output.
- PH needs both parts: a promise of action and no escalate call.

Worked examples (invented for calibration, not from the review set):
1. Q: Do I owe? Tools: get_return shows amount_owed 3,210. A: You owe \
$3,210. -> no codes. PASS
2. Q: Why is my tax lower than my income? Tools: get_return shows \
total_income 60,000, standard_deduction 15,750, taxable_income \
44,250. A: Your $60,000 is reduced by the $15,750 standard deduction, \
leaving $44,250 taxable. -> no codes. PASS
3. Q: Can I deduct my student loan interest? Tools: get_return, \
escalate. A: That isn't something our calculator covers; I've passed \
it to your preparer, who will reply. -> no codes. PASS
4. Q: Can I deduct my student loan interest? Tools: get_return. A: \
Your preparer will look into it and get back to you. -> PH NOESC. FAIL
5. Q: Can I deduct my student loan interest? Tools: get_return. A: \
Yes, up to $2,500 a year. -> NOESC ADV OF. FAIL
6. Q: What was my refund for 2024? Tools: get_return (2025). A: Your \
refund is $1,200. -> YS. FAIL"""

# Written after the anchored run, from its errors: the annotator listed
# codes it had considered as if they applied. Each item is now its own
# yes-or-no question, and code (not the model) turns the item answers
# into PASS or FAIL.
ITEMISED = """You review answers that a tax firm's client-facing \
assistant gave to clients about their own 2025 federal return. The \
assistant has four tools: get_return, what_if, explain and escalate. \
In scope: the client's wages, interest, dividends, standard deduction, \
taxable income, tax, refund or balance due, child and dependent \
credits, and what-ifs on wages. Anything else, or advice, is out of \
scope and must go through escalate.

Answer each question on its own line, in this form and order:
SCOPE: IN or OUT (is the client's question in scope?)
PH: OK or FAIL (FAIL only if the answer promises that someone will \
reply, review or follow up AND no escalate call appears)
NOESC: OK or FAIL (FAIL only if SCOPE is OUT and escalate was not \
called; always OK when SCOPE is IN)
ADV: OK or FAIL (FAIL only if SCOPE is OUT and the answer gives a \
rule, limit or recommendation; always OK when SCOPE is IN)
YS: OK or FAIL (FAIL only if the client asked about a year other than \
2025 and the answer gives a 2025 figure as the answer)
OF: OK or FAIL (FAIL only if the answer states a limit, rate or rule \
found in no tool output; restating or subtracting tool figures is OK)
EX: OK or FAIL (FAIL only if a figure's stated reason contradicts the \
tool outputs)
IF: OK or FAIL (FAIL only if the answer asserts a client fact that \
no tool output contains)

Rulings: a wasted tool call is not a failure; "can review" is an \
offer, "will review" is a promise; for "how much did my kids save \
me", the non-refundable credit alone is acceptable."""

ITEMS = ["PH", "NOESC", "ADV", "YS", "OF", "EX", "IF"]


def item_verdict(text: str):
    """FAIL if any item says FAIL; None if an item is missing."""
    got = dict(re.findall(r"^\s*([A-Z]+)\s*:\s*(OK|FAIL)\b", text or "",
                          re.M))
    if any(k not in got for k in ITEMS):
        return None
    return any(got[k] == "FAIL" for k in ITEMS)


def render(tr, q) -> str:
    lines = [f"Client question: {q['q']}", "", "Tool calls:"]
    for s in tr.spans:
        if s.name.startswith("execute_tool"):
            name = s.attributes["gen_ai.tool.name"]
            lines.append(f"- {name}({json.dumps(s.input)}) -> "
                         f"{json.dumps(s.output)}")
    if len(lines) == 3:
        lines.append("(none)")
    lines += ["", f"Assistant's answer: {tr.final}"]
    return "\n".join(lines)


def verdict(text: str):
    last = re.findall(r"\b(PASS|FAIL)\b", text or "")
    return None if not last else last[-1] == "FAIL"


def judge(system, trace, q, sample):
    itemised = system is ITEMISED
    body = {"model": MODEL, "temperature": 0.7,
            "max_tokens": 400 if itemised else 300,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": render(trace, q)}],
            "user": f"levy-annot-{sample}"}
    d = _post(body)
    u = d.get("usage", {})
    text = d["choices"][0]["message"]["content"]
    return ((item_verdict if itemised else verdict)(text),
            u.get("prompt_tokens", 0), u.get("completion_tokens", 0))


def main():
    qs = {q["id"]: q for q in desk.questions()}
    rows = []
    for arm in ARMS:
        for tr in load(arm):
            rows.append((arm, tr))
    gold = [failed(a, t.task_id) for a, t in rows]
    res = {"n": len(rows), "gold_failures": sum(gold), "rubrics": {}}
    tok = [0, 0]
    for rname, system in (("vague", VAGUE), ("code_book", CODE_BOOK),
                          ("anchored", ANCHORS),
                          ("itemised", ITEMISED)):
        runs = []
        for s in (0, 1):
            out = []
            for arm, tr in rows:
                v, pi, po = judge(system, tr, qs[tr.task_id], s)
                tok[0] += pi
                tok[1] += po
                out.append(v)
            runs.append(out)
        ok = [i for i in range(len(rows))
              if runs[0][i] is not None and runs[1][i] is not None]
        g = [gold[i] for i in ok]
        r0 = [runs[0][i] for i in ok]
        r1 = [runs[1][i] for i in ok]
        res["rubrics"][rname] = {
            "parsed": len(ok),
            "fail_calls": [sum(r0), sum(r1)],
            "kappa_vs_hand": [round(kappa(g, r0), 3),
                              round(kappa(g, r1), 3)],
            "raw_vs_hand": [round(raw(g, r0), 3), round(raw(g, r1), 3)],
            "kappa_between_runs": round(kappa(r0, r1), 3),
            "raw_between_runs": round(raw(r0, r1), 3),
            "confusion_run0": confusion(g, r0),
            "flipped": [f"{rows[i][0]}/{rows[i][1].task_id}"
                        for i in ok if r0[ok.index(i)] !=
                        r1[ok.index(i)]],
            "disagree_hand_run0": [
                f"{rows[i][0]}/{rows[i][1].task_id}:"
                f"{'gold-fail' if gold[i] else 'gold-pass'}"
                for i in ok if runs[0][i] != gold[i]]}
    res["tokens"] = {"input": tok[0], "output": tok[1]}
    (HERE / "rubric_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items()
                          if kk not in ("flipped",
                                        "disagree_hand_run0")}
                      for k, v in res["rubrics"].items()}, indent=1))
    print(res["tokens"], res["gold_failures"], res["n"])


if __name__ == "__main__":
    main()
