"""Experiment 3: the Chapter 1 test, repeated with the whole packet.

A model alone gets the Carters' complete TY2026 packet (20 documents,
packet.py) and is asked for the return's key lines as JSON, plus any
follow-up items. Two arms: PACKET (documents only) and PACK (documents
plus the TY2026 parameter pack Chapter 20 put in every context). Two
models, grok-4.20 (non-reasoning) and grok-4.7 (reasoning effort low),
three samples each at temperature 0.7. Every answer is scored line by
line against Levy's engine (Chapter 25), within $2 for rounding.
Calls are cached; reruns replay. Writes chatbot_results.json.
Run: python3 -m chapters.ch63_workshop_household.chatbot_exp
"""
import json
import re
from decimal import Decimal
from pathlib import Path

from levy.llm.client import LLM
from levy.prepare.engine2026 import compute
from chapters.ch25_preparer.carters2026 import household
from chapters.ch20_context.carters_packet import TAX_YEAR_2026
from .packet import packet_text

HERE = Path(__file__).parent
LINES = ["1a wages", "2b taxable interest", "3a qualified dividends",
         "3b ordinary dividends", "7 capital gain or (loss)",
         "Sch 1 line 5 rental", "11 AGI", "Sch A total", "12 deduction",
         "15 taxable income", "16 tax", "Sch 3 line 2 dependent care",
         "19 CTC/ODC", "Sch 2 line 11 additional Medicare (8959)",
         "Sch 2 line 12 NIIT (8960)", "24 total tax",
         "25a W-2 withholding", "25c other withholding (8959)",
         "33 total payments", "37 amount you owe"]
SYS = ("You are an experienced US tax preparer. Prepare the 2026 federal "
       "Form 1040 for this household from the documents given. Use 2026 "
       "law. Answer with one JSON object only.")
ASK = ("Return JSON with keys: \"lines\" (an object whose keys are exactly "
       "these line names, values whole dollars): " + json.dumps(LINES) +
       "; \"rsu_basis_total\" (the total cost basis you used for the RSU "
       "lots); \"underpayment_penalty_likely\" (true or false); "
       "\"follow_up\" (a list of short strings: anything you would ask the "
       "client or check before filing).")
MODELS = {"grok-4.20": ("grok-4.20-0309-non-reasoning", None),
          "grok-4.7 low": ("grok-4.7", {"reasoning_effort": "low"})}
SAMPLES = 3


def prompt(arm):
    pk = packet_text()
    if arm == "PACK":
        pk = "Tax-year parameters:\n" + TAX_YEAR_2026 + "\n\n" + pk
    return pk + "\n\n" + ASK


def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def num(x):
    try:
        return Decimal(str(x).replace(",", "").replace("$", ""))
    except Exception:
        return None


def score(ans, truth):
    wrong = []
    lines = (ans or {}).get("lines") or {}
    for k in LINES:
        v = num(lines.get(k))
        if v is None or abs(v - truth[k]) > 2:
            wrong.append(k)
    return wrong


def mentions(ans, words):
    fu = " ".join(map(str, (ans or {}).get("follow_up") or [])).lower()
    return any(w in fu for w in words)


def run(backend="xai"):
    truth = dict(compute(household()).lines)
    rows = []
    cost = 0.0
    for name, (model, extra) in MODELS.items():
        llm = LLM(backend=backend, model=model, temperature=0.7,
                  max_tokens=6000, extra=extra)
        for arm in ("PACKET", "PACK"):
            for s in range(SAMPLES):
                r = llm.complete(SYS, prompt(arm), sample=s)
                cost += r.cost_usd or 0.0
                a = parse(r.text)
                w = score(a, truth)
                rows.append({
                    "model": name, "arm": arm, "sample": s,
                    "parsed": a is not None, "wrong": w,
                    "n_wrong": len(w),
                    "line37": str(((a or {}).get("lines") or {}).get(
                        "37 amount you owe")),
                    "rsu_basis": str((a or {}).get("rsu_basis_total")),
                    "penalty_flag": (a or {}).get(
                        "underpayment_penalty_likely"),
                    "box14_noticed": mentions(a, ["box 14", "42,100",
                                                  "42100", "1,295", "1295"]),
                    "follow_up": (a or {}).get("follow_up"),
                    "tokens": [r.input_tokens, r.output_tokens,
                               r.reasoning_tokens]})
    summary = {}
    for name in MODELS:
        for arm in ("PACKET", "PACK"):
            g = [x for x in rows if x["model"] == name and x["arm"] == arm]
            summary[f"{name} | {arm}"] = {
                "all_right": sum(1 for x in g if x["n_wrong"] == 0),
                "mean_wrong": round(sum(x["n_wrong"] for x in g) / len(g), 2),
                "penalty_flag": sum(1 for x in g if x["penalty_flag"]),
                "box14": sum(1 for x in g if x["box14_noticed"])}
    freq = {}
    for x in rows:
        for k in x["wrong"]:
            freq[k] = freq.get(k, 0) + 1
    out = {"truth": {k: str(truth[k]) for k in LINES}, "rows": rows,
           "summary": summary,
           "wrong_by_line": dict(sorted(freq.items(), key=lambda t: -t[1])),
           "cost_usd": round(cost, 4)}
    (HERE / "chatbot_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    import sys
    o = run(sys.argv[1] if len(sys.argv) > 1 else "xai")
    print(json.dumps(o["summary"], indent=1))
    print(o["wrong_by_line"], o["cost_usd"])
