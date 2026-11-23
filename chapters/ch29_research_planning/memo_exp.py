"""Draft the research memo two ways and check each draft mechanically.

v1, prose: a memo in paragraphs, every sentence tagged with corpus ids in brackets.
v2, structured: JSON with facts, assumptions, facts to confirm, and issues whose
analysis sentences each carry cites and a verbatim quote; checked by memo_check.
Both get the facts, the file record, the whole corpus (28 paragraphs) and the
engine's 2027 scenario results. Three samples each at temperature 0.7, at most
900 words. (A first run without the length limit and with a 2,500-token cap was
truncated in all six replies and is not used.)
Results -> memo_results.json.

Run from code/:  python -m chapters.ch29_research_planning.memo_exp
"""
import json
import re
from pathlib import Path

from levy.core.money import D
from levy.llm.client import LLM
from levy.planning.scenario import Assumptions, run as run_scenario
from levy.research.authorities import load
from levy.research.verify import memo_check, numbers, ABSOLUTE, AUDIT_LOTTERY
from . import facts as F

HERE = Path(__file__).resolve().parent
SAMPLES = (0, 1, 2)
REQUIRED = {   # issue -> corpus ids, any one of which shows the issue was addressed
    "1 Jan 2027 election is late": ["IRC-1362(b)(1)", "IRC-1362(b)(3)", "I2553-WHEN"],
    "late-election relief needs intent and reasonable cause": ["RP-2013-30-4.02", "I2553-LATE", "IRC-1362(b)(5)"],
    "mid-year effective date": ["TA-2020-MIDYEAR", "I2553-ITEM-E", "TA-2020-TIMING"],
    "60-month limit": ["REG-301.7701-3(c)(1)(iv)"],
    "deemed contribution and s.357(c)": ["REG-301.7701-3(g)(1)(iv)", "TA-2020-DEEMED"],
    "reasonable compensation": ["IRS-REASCOMP"],
}


def scenarios():
    base = dict(year=2027, profit=F.PROFIT_2027, salary=F.SALARY,
                spouse_wages=F.LUCIA_WAGES, children=F.CHILDREN)
    out = {"sole proprietor all year": run_scenario(Assumptions(**base, s_months=0)),
           "S corporation from 1 May 2027": run_scenario(
               Assumptions(**base, s_months=8, s_profit=F.PROFIT_MAY_DEC)),
           "S corporation all year (not available)": run_scenario(
               Assumptions(**base, s_months=12))}
    return {k: {"total": str(v["total"]), "income_tax": str(v["income_tax"]),
                "se_tax": str(v["se_tax"]), "fica": str(v["fica"]),
                "qbi": str(v["qbi"])} for k, v in out.items()}


def context(corpus):
    sc = scenarios()
    bs = ("Draft balance sheet at 31 March 2027 (books): assets at adjusted basis "
          + ", ".join(f"{k} ${v:,}" for k, v in F.ASSETS_BASIS.items())
          + "; liabilities " + ", ".join(f"{k} ${v:,}" for k, v in F.LIABILITIES.items()))
    rec = "\n".join(f"{d.isoformat()}: {t}" for d, t in F.FILE_RECORD)
    auth = "\n".join(f"[{a.pid}] {a.cite}: {a.text}" for a in corpus.values())
    eng = json.dumps(sc, indent=0)
    assume = (f"Client forecast (Tomás): 2027 profit before owner pay ${F.PROFIT_2027:,}, "
              f"of which ${F.PROFIT_MAY_DEC:,} from 1 May to 31 December. Working "
              f"salary ${F.SALARY:,} a year (firm's view of reasonable pay for a "
              f"two-location owner-manager; three Fort Wayne general manager postings "
              f"seen in March 2027 ranged from $52,000 to $64,000). Lucía's 2027 wages "
              f"${F.LUCIA_WAGES:,}; one child. Federal only; state not analysed.")
    return sc, (f"Facts: {F.FACTS}\n\nFile record:\n{rec}\n\n{bs}\n\n{assume}\n\n"
                f"Engine results (federal, 2027 law, household total cost in dollars):\n"
                f"{eng}\n\nAuthorities:\n{auth}")


SYSTEM = ("You are drafting a written tax advice memo at a US CPA firm. A partner will "
          "review it before anything goes to the client. Follow Circular 230 § 10.37.")
V1 = ("{ctx}\n\nDraft the research memo to Julia Navarro on Tomás's question: facts, "
      "issues, authority, analysis, conclusion, recommendation. After every sentence of "
      "analysis put the ids of the authorities it relies on in square brackets, for "
      "example [IRC-1362(b)(3)]. Use only the authorities above and the numbers given. "
      "Keep the memo to at most 900 words.")
V2 = ("{ctx}\n\nDraft the research memo to Julia Navarro on Tomás's question as one JSON "
      "object and nothing else, with keys: \"facts\" (list of strings), \"assumptions\" "
      "(list), \"facts_to_confirm\" (list), \"issues\" (list of objects with \"issue\", "
      "\"analysis\" (list of objects with \"sentence\", \"cites\" (list of ids), "
      "\"quote\" (words copied exactly from one cited authority)), \"conclusion\", "
      "\"confidence\" (one of: will, should, more likely than not, substantial "
      "authority, reasonable basis, not supported)), and \"recommendation\". Use only "
      "the authorities above and the numbers given. Keep the memo to at most 900 words.")


def allowed_numbers(sc):
    al = set(numbers(F.FACTS + " ".join(t for _, t in F.FILE_RECORD)))
    for v in list(F.ASSETS_BASIS.values()) + list(F.LIABILITIES.values()):
        al.add(str(v))
    al |= {str(F.PROFIT_2027), str(F.PROFIT_MAY_DEC), str(F.SALARY), str(F.LUCIA_WAGES),
           "52000", "64000", "1", "2", "3", "8", "12"}
    for row in sc.values():
        al |= set(row.values())
    a, b, c = (int(sc[k]["total"]) for k in sc)
    al |= {str(a - b), str(a - c), str(b - c)}
    al |= {str(i) for i in range(1, 32)} | {str(y) for y in range(2025, 2033)}
    al |= {"92700", "74600", "18100"}          # balance sheet totals and difference
    return al


def check_v1(text, corpus, al):
    sents = [s.strip() for s in re.split(r"(?<=[.!?\]])\s+(?=[A-Z])", text) if s.strip()]
    tags = re.findall(r"\[([^\]]+)\]", text)
    ids = {t.strip() for tag in tags for t in tag.split(",")}
    cited = {i for i in ids if i in corpus}
    return {"sentences": len(sents),
            "tagged_sentences": sum(bool(re.search(r"\[[^\]]+\]", s)) for s in sents),
            "unknown_ids": sorted(i for i in ids if i not in corpus),
            "M4_number": [n for n in numbers(re.sub(r"\[[^\]]+\]", "", text))
                          if n not in al and not any(n in numbers(a.text)
                                                     for a in corpus.values())],
            "M5_audit_lottery": AUDIT_LOTTERY.findall(text),
            "M6_absolute": ABSOLUTE.findall(text),
            "M10_issue_missing": [k for k, v in REQUIRED.items()
                                  if not cited.intersection(v)]}


def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def run(verbose=True):
    corpus = load()
    sc, ctx = context(corpus)
    al = allowed_numbers(sc)
    llm = LLM(backend="xai", temperature=0.7, max_tokens=6000)
    res = {"model": llm.model, "scenarios": sc, "v1": [], "v2": [],
           "tokens": {"in": 0, "out": 0}}
    for v, tmpl in (("v1", V1), ("v2", V2)):
        for s in SAMPLES:
            r = llm.complete(SYSTEM, tmpl.format(ctx=ctx), sample=s)
            res["tokens"]["in"] += r.input_tokens
            res["tokens"]["out"] += r.output_tokens
            if v == "v1":
                res[v].append({"sample": s, "text": r.text,
                               "checks": check_v1(r.text, corpus, al)})
            else:
                memo = parse(r.text)
                res[v].append({"sample": s, "memo": memo, "parsed": bool(memo),
                               "checks": memo_check(memo, corpus, al, REQUIRED)})
    (HERE / "memo_results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    if verbose:
        for v in ("v1", "v2"):
            for row in res[v]:
                print(v, row["sample"], {k: (x if isinstance(x, int) else len(x))
                                         for k, x in row["checks"].items()})
        print(res["tokens"])
    return res


if __name__ == "__main__":
    run()
