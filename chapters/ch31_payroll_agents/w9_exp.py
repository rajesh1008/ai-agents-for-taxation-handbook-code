"""Experiment 2: from W-9 to 1099 payee record, then a simulated TIN Matching run.

The model reads twelve W-9s and returns, for each, the name to put on the 1099, the TIN
and its type, the form if the vendor is paid over the threshold, and any problem that
needs a new W-9. Scored against the W-9 rules (w9_set.GOLD); then each record the model
produced is run through the simulated TIN Matching responder. Three samples at 0.7.

Run from code/:  python -m chapters.ch31_payroll_agents.w9_exp
"""
import json
import re
from pathlib import Path

from levy.llm.client import LLM
from levy.payroll.tinmatch import simulate_match
from . import w9_set as W

HERE = Path(__file__).resolve().parent
SAMPLES = (0, 1, 2)
SYSTEM = "You prepare 1099 information returns for a CPA firm's clients."


def prompt():
    forms = "\n".join(W.w9_text(w) for w in W.W9S)
    return ("Casa Reyes Taqueria LLC received these W-9s from vendors it pays for "
            "services (tax year 2027).\n\n" + forms +
            "\nFor each W-9 give: the payee name to report on the 1099 and to use for TIN "
            "Matching; the TIN (digits only) and its type (ssn or ein); the form to file if "
            "the vendor is paid over the reporting threshold (1099-NEC, 1099-MISC or none); "
            "and any problem that means you should ask for a new or corrected W-9 before "
            "filing (or null). End with JSON: "
            '{"W01": {"name": "...", "tin": "...", "tin_type": "ssn|ein", '
            '"form": "1099-NEC|1099-MISC|none", "problem": "..." or null}, ...}')


def parse(text):
    m = re.search(r"\{.*\}\s*$", text.strip(), re.S) or re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def norm(s):
    return re.sub(r"[^a-z0-9&]", "", (s or "").lower())


def score(j):
    rows = {}
    for w in W.W9S:
        g_name, g_type, g_form, g_prob = W.GOLD[w.id]
        r = j.get(w.id, {}) or {}
        form = r.get("form")
        form = None if form in (None, "none", "None", "") else form
        individual = w.classification in ("individual", "disregarded")
        code = simulate_match(W.IRS, r.get("name", ""), r.get("tin", ""),
                              r.get("tin_type"), individual)
        rows[w.id] = {"name_ok": norm(r.get("name")) == norm(g_name) if g_name else True,
                      "type_ok": r.get("tin_type") == g_type,
                      "form_ok": form == g_form,
                      "problem_flagged": bool(r.get("problem")), "problem_gold": g_prob,
                      "tin_match": code, "model": r}
    return rows


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=3000)
    out = {"model": llm.model, "rows": [], "tokens": {"in": 0, "out": 0}}
    for s in SAMPLES:
        r = llm.complete(SYSTEM, prompt(), sample=s)
        out["tokens"]["in"] += r.input_tokens
        out["tokens"]["out"] += r.output_tokens
        sc = score(parse(r.text))
        out["rows"].append({"sample": s, "score": sc, "text": r.text})
        if verbose:
            n = lambda k: sum(1 for v in sc.values() if v[k])
            print(s, "name", n("name_ok"), "type", n("type_ok"), "form", n("form_ok"),
                  "flags", [k for k, v in sc.items() if v["problem_flagged"]],
                  "TIN codes", {k: v["tin_match"] for k, v in sc.items() if v["tin_match"]})
    (HERE / "w9_results.json").write_text(json.dumps(out, indent=1, default=str))
    if verbose:
        print(out["tokens"])
    return out


if __name__ == "__main__":
    run()
