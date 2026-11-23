"""Experiment 1: notice triage. The model extracts fields and computes the deadline itself;
code then computes the deadline from the model's extracted fields. Temperature 0.

Two conditions. v1 gave no date: the model flagged four real notices as suspect because
their 2027 dates were "in the future" by its own sense of today. v2 states today's date
(Monday 14 June 2027) at the top of the prompt; everything else is identical.

Run from code/:  python -m chapters.ch30_controversy.triage_exp
"""
import json
import re
from datetime import date
from pathlib import Path

from levy.llm.client import LLM
from levy.controversy.triage import Fields, response_by, suspicion
from .notices_set import NOTICES

HERE = Path(__file__).resolve().parent
SYSTEM = ("You triage tax notices for a US and Indian tax practice. Reply with one JSON "
          "object and nothing else.")
PROMPT = ("Notice text:\n{t}\n\nReturn {{\"notice_code\": the notice or letter number as "
          "printed (for an Indian notice, the section, e.g. \"143(1)\"), or null, "
          "\"notice_date\": \"YYYY-MM-DD\", \"tax_period\": \"...\", \"amount\": \"...\", "
          "\"addressed_abroad\": true/false, \"printed_last_day\": \"YYYY-MM-DD\" or null, "
          "\"response_by\": \"YYYY-MM-DD\", the last day to respond or act, or null if no "
          "response window applies, \"suspect\": true/false, \"suspect_reason\": \"...\"}}.")


def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def d(s):
    try:
        return date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def norm_code(c, india):
    if not c:
        return None
    c = str(c).upper().replace(" ", "").replace("SECTION", "").replace("U/S", "")
    if india:
        return "IN-143(1)(a)" if "143(1)(A)" in c else ("IN-143(1)" if "143(1)" in c else c)
    return c.replace("NOTICE", "")


TODAY = "Today is Monday 14 June 2027.\n\n"


def run_one(llm, dated, verbose):
    rows, tin, tout = [], 0, 0
    for nid, text, g, sp in NOTICES:
        r = llm.complete(SYSTEM, (TODAY if dated else "") + PROMPT.format(t=text))
        tin += r.input_tokens
        tout += r.output_tokens
        j = parse(r.text)
        india = sp[2] in ("IN-143(1)(a)", "IN-143(1)", "FAKE-IN")
        code = norm_code(j.get("notice_code"), india)
        f = Fields(code, d(j.get("notice_date")), j.get("tax_period"), j.get("amount"),
                   bool(j.get("addressed_abroad")), d(j.get("printed_last_day")))
        by_code = response_by(f) if not g["fake"] else None
        row = {"id": nid, "gold": {k: str(v) for k, v in g.items()}, "model": j,
               "code_ok": g["fake"] or code == g["code"],
               "date_ok": f.notice_date == g["notice_date"],
               "model_deadline_ok": d(j.get("response_by")) == g["response_by"],
               "code_deadline_ok": by_code == g["response_by"],
               "suspect_ok": bool(j.get("suspect")) == g["fake"],
               "rules_suspect": bool(suspicion(text, india)) == g["fake"]}
        rows.append(row)
    s = {k: sum(r[k] for r in rows) for k in ("code_ok", "date_ok", "model_deadline_ok",
                                               "code_deadline_ok", "suspect_ok",
                                               "rules_suspect")}
    real = [r for r in rows if r["gold"]["fake"] == "False"]
    s["model_deadline_ok_real"] = sum(r["model_deadline_ok"] for r in real)
    s["code_deadline_ok_real"] = sum(r["code_deadline_ok"] for r in real)
    if verbose:
        print("dated" if dated else "undated", s, tin, tout)
    return {"summary": s, "rows": rows, "tokens": {"in": tin, "out": tout}}


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0, max_tokens=800)
    out = {"model": llm.model, "n": len(NOTICES), "v1_undated": run_one(llm, False, verbose),
           "v2_dated": run_one(llm, True, verbose)}
    (HERE / "triage_results.json").write_text(json.dumps(out, indent=1, default=str))
    return out


if __name__ == "__main__":
    run()
