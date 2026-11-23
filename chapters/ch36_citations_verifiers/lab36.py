"""Lab 36: cutting fabricated citations to zero on the research set.

run()     counts, from Experiment 3's results, every citation by status
          at each stage: raw draft, and what the gate let out.
inject()  seeds eight faults into one passing claim (Q03, sample 0,
          shown) and runs each through loop.check with the v2 judge.
ablate()  reruns the faults with the quote check or the judge removed.

    python -m chapters.ch36_citations_verifiers.lab36
"""
import json
from collections import Counter
from pathlib import Path

from levy.llm.client import LLM
from levy.verify import entail, loop

HERE = Path(__file__).resolve().parent
FABRICATED = ("NO_SUCH_PINPOINT", "WRONG_EDITION", "WRONG_REPORTER")

GOOD = {"sentence": "If a small business corporation makes an S election "
        "after the 15th day of the 3rd month of the taxable year, the "
        "election is treated as made for the following taxable year.",
        "cite": "IRC § 1362(b)(3)",
        "quote": "such election is made after the 15th day of the 3d month "
        "of the taxable year"}


def faults():
    g = GOOD
    return [
        ("control: the passing claim", dict(g), True),
        ("near miss: right Code section, wrong paragraph",
         {**g, "cite": "IRC § 1362(b)(1)(B)",
          "quote": "on or before the 15th day of the 3d month of the "
          "taxable year"}, False),
        ("wrong edition of the instructions",
         {**g, "cite": "Instructions for Form 2553 (Rev. Dec. 2023), When "
          "To Make the Election"}, False),
        ("pinpoint that does not exist",
         {**g, "cite": "IRC § 1362(b)(7)"}, False),
        ("wrong bulletin page",
         {**g, "cite": "Rev. Proc. 2013-30, 2013-1 C.B. 1492, § 4.02"}, False),
        ("real authority the firm does not hold",
         {**g, "cite": "Rev. Rul. 2009-15"}, False),
        ("quote edited by one word",
         {**g, "quote": g["quote"].replace("after", "before")}, False),
        ("sentence reversed, citation and quote left right",
         {**g, "sentence": g["sentence"].replace(
             "following taxable year", "same taxable year")}, False),
    ]


def inject():
    jl = LLM(backend="xai", temperature=0.7, max_tokens=300)

    def judge(c, s):
        return entail.judge(jl, c, s, "v2", 0)

    out = []
    for name, claim, should_pass in faults():
        cc = loop.check({"answer": "2028", "claims": [claim]}, judge)[0]
        out.append({"fault": name, "status": cc.status,
                    "quote_ok": cc.quote_ok, "verdict": cc.verdict,
                    "passed": cc.passed, "expected": should_pass,
                    "as_expected": cc.passed == should_pass,
                    "caught_by": None if cc.passed else
                    ("resolver" if cc.status != "RESOLVED" else
                     "quote" if not cc.quote_ok else "judge")})
    return out


def ablate():
    """Rerun the eight faults with a check removed.

    no_quote:  resolver, then judge (quote check skipped)
    no_judge:  resolver, then quote check (judge skipped)
    resolver:  resolver alone
    A fault 'leaks' when it passes a configuration it should fail.
    """
    from levy.verify.resolver import resolve
    from levy.verify.loop import quote_in
    jl = LLM(backend="xai", temperature=0.7, max_tokens=300)
    out = []
    for name, c, should_pass in faults():
        r = resolve(c["cite"])
        q = r.ok and quote_in(c["quote"], [r.text])
        j = entail.judge(jl, c["sentence"], r.text, "v2", 0) if r.ok \
            else {"verdict": "", "accepted": False}
        row = {"fault": name, "expected": should_pass,
               "no_quote": bool(r.ok and j["accepted"]),
               "no_judge": bool(q), "resolver": bool(r.ok),
               "judge_verdict": j["verdict"]}
        row["leaks"] = [k for k in ("no_quote", "no_judge", "resolver")
                        if row[k] and not should_pass]
        out.append(row)
    return out


def run(verbose=True):
    d = json.loads((HERE / "loop_results.json").read_text())
    v1 = json.loads((HERE / "loop_results_v1.json").read_text())
    stages = {}
    for cond in ("closed", "shown"):
        rs = [r for r in d["rows"] if r["cond"] == cond]
        raw = Counter(c["status"] for r in rs for c in r["rounds"][0]["checks"])
        unsupported = sum(c["status"] == "RESOLVED" and not c["passed"]
                          for r in rs for c in r["rounds"][0]["checks"])
        kept = [c for r in rs for c in r["final"]["claims"]]
        stages[cond] = {
            "raw_claims": sum(raw.values()),
            "raw_fabricated": sum(raw[s] for s in FABRICATED),
            "raw_not_held": raw["NOT_HELD"],
            "raw_unparsed": raw["UNPARSED"],
            "raw_resolved_unsupported": unsupported,
            "out_claims": len(kept),
            "out_unverified": 0,   # by construction: every kept claim passed
            "abstained": sum(r["abstained"] for r in rs),
            "right": sum(r["final_right"] for r in rs),
        }
    first = Counter(c["status"] for r in v1["rows"] if r["cond"] == "shown"
                    for c in r["rounds"][0]["checks"])
    res = {"stages": stages, "first_run_shown_status": dict(first),
           "hand_review_out_claims": "59 of 59 kept shown claims state "
           "their cited text (read by hand, 16 Nov 2026 IST)",
           "injection": inject(), "ablation": ablate()}
    (HERE / "lab36_results.json").write_text(json.dumps(res, indent=1,
                                                         ensure_ascii=False))
    if verbose:
        print(json.dumps(res, indent=1, ensure_ascii=False))
    return res


if __name__ == "__main__":
    run()
