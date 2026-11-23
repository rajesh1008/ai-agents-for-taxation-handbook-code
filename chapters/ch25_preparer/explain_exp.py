"""xAI explains the Carters' 2026 lines; Levy checks figures and citations.

Conditions:
  template   deterministic explain_return (baseline, should be clean)
  model      grok-4.20-0309-non-reasoning writes each line; checked

Run from code/:  python -m chapters.ch25_preparer.explain_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM
from levy.prepare.explain import (explain_return, check_explanation,
                                  Explanation, ALLOWED_CITES)
from chapters.ch25_preparer.carters2026 import household, run as carters_run

HERE = Path(__file__).parent
OUT = HERE / "explain_exp_results.json"

SYS = (
    "You are Levy, a US tax preparer. Explain ONE Form 1040 line for tax "
    "year 2026. Use only figures given in the user message. Cite only from "
    "this list, comma-separated: " + ", ".join(sorted(ALLOWED_CITES)) + ". "
    "Reply with JSON: {\"text\": \"...\", \"citations\": [\"...\"]}. "
    "Every dollar amount in text must appear in the user message."
)


def model_explain(llm: LLM, line: str, value, context: str) -> Explanation:
    user = (f"Line: {line}\nValue: {value}\nContext:\n{context}\n"
            f"Write one or two sentences explaining how the value was "
            f"reached. Include the value itself.")
    r = llm.complete(SYS, user)
    text, cites = r.text, []
    try:
        start = text.find("{")
        end = text.rfind("}") + 1
        obj = json.loads(text[start:end])
        text = obj.get("text", text)
        cites = list(obj.get("citations", []))
        flat = []
        for c in cites:
            if isinstance(c, str) and "," in c:
                flat.extend(x.strip() for x in c.split(",") if x.strip())
            else:
                flat.append(c)
        cites = flat
    except Exception:
        cites = ["Form 1040"]
    return Explanation(line, text, cites)


def run(verbose=True):
    h = household()
    ret, _ = carters_run(verbose=False)
    lines_ctx = "\n".join(f"{k}: {v}" for k, v in ret.lines.items())
    # template baseline
    templ = explain_return(ret, h)
    templ_issues = sum(len(e.issues) for e in templ)
    # model
    llm = LLM(backend="xai", temperature=0.0, max_tokens=300)
    targets = ["1a wages", "11 AGI", "12 deduction", "16 tax",
               "Sch 3 line 2 dependent care", "19 CTC/ODC",
               "24 total tax", "37 amount you owe"]
    modelled = []
    for line in targets:
        e = model_explain(llm, line, ret.lines[line], lines_ctx)
        e.issues = check_explanation(e.text, e.citations, ret)
        modelled.append(e)
    model_issues = sum(len(e.issues) for e in modelled)
    model_clean = sum(1 for e in modelled if not e.issues)
    out = {
        "template_n": len(templ),
        "template_issues": templ_issues,
        "model_n": len(modelled),
        "model_clean": model_clean,
        "model_issues": model_issues,
        "model_lines": [
            {"line": e.line, "text": e.text, "citations": e.citations,
             "issues": e.issues} for e in modelled
        ],
        "cached_flags": "see per-call LLMResult.cached",
    }
    OUT.write_text(json.dumps(out, indent=2, default=str))
    if verbose:
        print(json.dumps({k: out[k] for k in
                          ("template_n", "template_issues", "model_n",
                           "model_clean", "model_issues")}, indent=2))
        for e in modelled:
            flag = "CLEAN" if not e.issues else f"ISSUES {e.issues}"
            print(f"  {e.line}: {flag}")
            print(f"    {e.text[:100]}")
    return out


if __name__ == "__main__":
    run()
