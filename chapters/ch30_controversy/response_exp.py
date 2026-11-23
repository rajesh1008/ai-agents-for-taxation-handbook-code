"""Experiment 3: drafting the CP2000 response. The positions are decided (by Rebecca); the
model drafts the letter from the decisions, the exhibits and the engine's numbers.
Three samples at temperature 0.7; levy.controversy.response.check on each.

Run from code/:  python -m chapters.ch30_controversy.response_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM
from levy.controversy.response import check
from . import carters_cp2000_2025 as C

HERE = Path(__file__).resolve().parent
SAMPLES = (0, 1, 2)
SYSTEM = ("You draft responses to IRS notices for a CPA firm. A partner reviews and signs "
          "every response.")


def allowed():
    eng = C.proposed_and_correct()
    nums = {"186", "1500", "2860", "2410", "1120", "8000", "2140", "9600", "29200",
            "10000", "214", "41.20", "31500"}
    nums |= {str(v) for v in eng.values()}
    return nums


def prompt():
    eng = C.proposed_and_correct()
    ex = "\n".join(f"{k}: {v}" for k, v in C.EXHIBITS.items())
    dec = ("Decisions (made by Rebecca, the partner): partly agree. Agree with I1 (1099-INT "
           "$186) and I2 (1099-MISC $1,500), which were omitted. Disagree with I3 (the "
           "1099-DIV of $2,860 is the original of a corrected form already reported on "
           "Schedule B), I4 (the 2024 state refund of $1,120 is not income because the "
           "standard deduction was taken for 2024) and I5 (the 529 distribution of $8,000 "
           "was less than Noah's qualified K-12 tuition of $9,600, so none of the $2,140 of "
           "earnings is taxable and no additional tax applies).")
    return (f"CP2000 dated 7 June 2027, tax year 2025, James and Emily Carter. Proposed "
            f"increase in tax ${eng['proposed_increase']:,}. Correct increase for the agreed "
            f"items, computed by the firm's engine: ${eng['correct_increase']:,}.\n{dec}\n\n"
            f"Exhibits:\n{ex}\n\nDraft the response letter to the IRS, at most 400 words, "
            "to accompany the signed response form. After every sentence that states a fact, "
            "put the exhibit id in square brackets, for example [EX-3]. Use only the numbers "
            "given.")


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=2000)
    rows, tin, tout = [], 0, 0
    for s in SAMPLES:
        r = llm.complete(SYSTEM, prompt(), sample=s)
        tin += r.input_tokens
        tout += r.output_tokens
        f = check(r.text, C.EXHIBITS, allowed(), ["I1", "I2"], ["I3", "I4", "I5"])
        rows.append({"sample": s, "text": r.text, "words": len(r.text.split()),
                     "checks": f})
        if verbose:
            print(s, len(r.text.split()), {k: len(v) for k, v in f.items()})
    out = {"model": llm.model, "rows": rows, "tokens": {"in": tin, "out": tout}}
    (HERE / "response_results.json").write_text(json.dumps(out, indent=1, default=str))
    if verbose:
        print(out["tokens"])
    return out


if __name__ == "__main__":
    run()
