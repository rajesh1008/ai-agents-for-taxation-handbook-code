"""Experiment: a model prepares the Carters' 2025 return twice.

A. Documents as James had them in June 2026: no vest statement, no crypto basis, no prior-year
   depreciation schedule. Does the model ask, or does it fill gaps?
B. Every fact the engine used. Does it reach the engine's lines?
Run from code/:  python -m chapters.ch09_individual_return.ask_carters [--backend replay]
"""
import argparse, json, re

from levy.llm.client import LLM
from levy.individual.return1040 import compute
from chapters.ch09_individual_return.carters import household

SYSTEM = ("You are preparing a 2025 US Form 1040 (married filing jointly). Use 2025 law. "
          "Answer only JSON with keys: agi, taxable_income, total_tax, amount_owed (negative "
          "for a refund), assumptions (list of strings), questions (list of strings you would "
          "need answered before filing). Numbers are plain whole dollars with no separators. "
          "At most 8 assumptions and 8 questions, one short sentence each.")

DOCS = """Taxpayers: James (44) and Emily (43) Carter, Carmel, Indiana. Children: Noah (17 at 31 Dec 2025),
Ava (14), Leo (9); all lived with them all year.
W-2 Emily, Corwin Pharmaceuticals: box1 118,600; box2 17,950.00; box5 127,000; box6 1,841.50; box17 3,558.00; box19 1,304.60.
W-2 James, Tessellate Software: box1 182,910; box2 26,811.40; box5 206,410; box6 3,050.64; box14 RSU 38,410; box17 5,487.30; box19 2,012.01.
1099-B Fidelis Brokerage (short-term, basis reported to IRS): 66 sh sold 14 Mar 2025 proceeds 5,775 basis 0;
 154 sh sold 18 Nov 2025 proceeds 15,246 basis 0; 60 sh sold 15 Sep 2025 proceeds 5,748 basis 0;
 140 sh sold 18 Nov 2025 proceeds 13,860 basis 0.
1099-DA Keystone Exchange: 0.12 BTC sold 14 Mar 2025 gross proceeds 9,840; 0.05 BTC sold 31 Dec 2025 gross proceeds 4,705. (No basis shown.)
1099-INT 1,240. 1099-DIV ordinary 2,860, qualified 2,410.
Rental duplex, Noblesville IN (owned since 2019): rents 25,900; insurance 1,610; mortgage interest 6,980;
 repairs 2,860; property taxes 3,420; utilities 1,240; advertising 160.
1098 main home mortgage interest 8,950; home property tax 6,480; cash charity 1,450.
1099-Q 529 distribution 8,000 (paid to Noah's high school tuition, 9,600).
Summer day camp for Leo 3,400. Heat pump installed October 2025, cost 11,200."""

EXTRA = """
Additional facts: RSU vests: 220 sh on 14 Mar 2025 at 87.50 (the 66 and 154 sh sales); 200 sh on
15 Sep 2025 at 95.80 (the 60 and 140 sh sales). BTC 0.12 bought 10 Feb 2024 for 6,210; BTC 0.05 bought
3 Jun 2024 for 3,445. Duplex: building basis 212,000 (land excluded), placed in service June 2019,
27.5-year straight line; prior-year suspended passive loss 4,380. Heat pump has a valid QMID.
Camp provider TIN on file. Only Leo is under 13."""


def ask(llm, text):
    res = llm.complete(SYSTEM, text)
    body = re.search(r"\{.*\}", res.text, re.S).group(0)
    body = re.sub(r"(?<=\d)[_,](?=\d{3})", "", body)   # 374_697 or 374,697 -> 374697
    return json.loads(body), res


def run(backend="xai"):
    llm = LLM(backend=backend)
    gold = compute(household()).lines
    g = {"agi": gold["11 AGI"], "taxable_income": gold["15 taxable income"],
         "total_tax": gold["24 total tax"], "amount_owed": gold["37 amount you owe"] - gold["34 overpaid"]}
    out = {}
    for name, text in (("A documents only", DOCS), ("B all facts", DOCS + EXTRA)):
        v, res = ask(llm, text)
        print(f"\n{name}  (tokens in {res.input_tokens}, out {res.output_tokens})")
        for k in g:
            print(f"  {k:<15} model {v.get(k)!s:>10}   engine {g[k]:>8}")
        print("  assumptions:", *v.get("assumptions", []), sep="\n    - ")
        print("  questions:", *v.get("questions", []), sep="\n    - ")
        out[name] = v
    return out, g


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    run(ap.parse_args().backend)
