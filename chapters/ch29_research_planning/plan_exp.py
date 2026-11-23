"""Can a model compute the 2027 scenarios itself? Compared with levy.planning.scenario.

The model gets every parameter the engine uses (2027 brackets, standard deduction,
child tax credit, wage base, FICA, SE, FUTA and SUTA rules, the QBI rule, the
profit split and the salary) and is asked for the household's total federal cost
in three scenarios. Three samples at temperature 0.7. Results -> plan_results.json.

Run from code/:  python -m chapters.ch29_research_planning.plan_exp
"""
import json
import re
from pathlib import Path

from levy.llm.client import LLM
from .memo_exp import scenarios

HERE = Path(__file__).resolve().parent
SAMPLES = (0, 1, 2)
SYSTEM = "You are a careful US tax planner. Show your working, then give the JSON asked for."
PROMPT = """Compute the 2027 total federal cost for a married couple filing jointly in three scenarios.

Household: spouse W-2 wages $42,400; one child under 17 (child tax credit $2,300, no phase-out at this income); standard deduction $33,200; no other income or deductions.
2027 MFJ brackets: 10% to $25,600; 12% to $104,050; 22% to $218,250; 24% to $416,650; 32% to $529,100; 35% to $793,650; 37% above. Compute tax on the exact taxable income with these brackets and round to whole dollars.
Business: profit before any owner pay $138,000 for 2027, of which $104,000 is earned 1 May to 31 December and $34,000 in January to April.
Self-employment tax: net earnings = 92.35% of Schedule C profit; 12.4% Social Security on net earnings up to $192,300 less the owner's W-2 Social Security wages; 2.9% Medicare on all net earnings; half of SE tax is an adjustment to income.
S corporation: salary $58,000 a year, paid only for the months it is an S corporation (8/12 of $58,000 if from 1 May). Employer and employee each pay 6.2% Social Security and 1.45% Medicare on the salary. FUTA $42. Indiana SUTA 2.5% of the first $9,500 of salary. Extra compliance cost $2,400 in any year with S status. The business's deductible costs are the salary, the employer FICA, FUTA, SUTA and the $2,400; the rest of the S-period profit passes through.
QBI deduction: 20% of qualified business income (Schedule C profit less half of SE tax, plus the S corporation pass-through; the salary is not QBI), limited to 20% of taxable income before the QBI deduction. Below the threshold; no other limits.
Total federal cost = income tax after the credit + SE tax + both halves of FICA on the salary + FUTA + SUTA + $2,400 compliance cost in S years.

Scenarios: A, sole proprietor all year. B, S corporation from 1 May 2027 (Schedule C for January to April). C, S corporation all year (profit $138,000 all in the S corporation).

End with one line of JSON: {"A": total, "B": total, "C": total}."""


def run(verbose=True):
    eng = scenarios()
    gold = [int(v["total"]) for v in eng.values()]
    llm = LLM(backend="xai", temperature=0.7, max_tokens=3000)
    res = {"model": llm.model, "engine": dict(zip("ABC", gold)), "rows": [],
           "tokens": {"in": 0, "out": 0}}
    for s in SAMPLES:
        r = llm.complete(SYSTEM, PROMPT, sample=s)
        res["tokens"]["in"] += r.input_tokens
        res["tokens"]["out"] += r.output_tokens
        m = re.findall(r"\{[^{}]*\"A\"[^{}]*\}", r.text)
        try:
            got = {k: int(round(float(str(v).replace(",", "").replace("$", ""))))
                   for k, v in json.loads(m[-1]).items()}
        except (IndexError, ValueError, json.JSONDecodeError):
            got = {}
        err = {k: (got[k] - g) if k in got else None for k, g in zip("ABC", gold)}
        save_b = (got["A"] - got["B"]) if {"A", "B"} <= set(got) else None
        res["rows"].append({"sample": s, "got": got, "error": err,
                            "saving_B": save_b, "text": r.text})
    (HERE / "plan_results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    if verbose:
        print("engine", res["engine"], "saving B", gold[0] - gold[1])
        for row in res["rows"]:
            print(row["sample"], row["got"], row["error"], row["saving_B"])
        print(res["tokens"])
    return res


if __name__ == "__main__":
    run()
