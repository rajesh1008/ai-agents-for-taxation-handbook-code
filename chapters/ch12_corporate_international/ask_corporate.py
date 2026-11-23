"""Experiment: ten corporate and international computations, model vs Levy's engines.

Gold answers come from levy.corporate; each question asks for one to three numbers. Run from
code/:  python -m chapters.ch12_corporate_international.ask_corporate [--backend replay]
"""
import argparse, json, re

from levy.core.money import D
from levy.corporate import pillar2, tp, withholding as wh
from levy.corporate.provision import deferred_expense
from levy.llm.client import LLM
from . import northbridge_provision as prov

V9 = "6.8, 8.9, 9.7, 10.4, 11.2, 12.5, 13.1, 14.6, 17.3"
V8 = "6.8, 8.9, 9.7, 10.4, 11.2, 12.5, 13.1, 14.6"
_v = lambda s: [D(x.strip()) for x in s.split(",")]
_docs = wh.TreatyDocs(True, True, True, True)
_nodocs = wh.TreatyDocs(True, False, True, True)


def _r3(r):
    return [r["low"], r["high"], r["median"]]


CASES = [
    ("In October 2026 an Indian company pays a German company Rs 2.4 crore of fees for "
     "technical services. The German company's total Indian income exceeds Rs 1 crore but "
     "not Rs 10 crore. It has a TRC, has filed Form 41, has no PE in India, and the "
     "principal purpose test is satisfied. What TDS rate (percent) applies?",
     [wh.india_tds(D(1), "fts", "DE", D(24_000_000), _docs)["rate"] * 100]),
    ("Same payment, but the German company has not filed Form 41. What TDS rate (percent, "
     "including surcharge and cess) applies?",
     [wh.india_tds(D(1), "fts", "DE", D(24_000_000), _nodocs)["rate"] * 100]),
    ("A US corporation pays a German corporation (valid Form W-8BEN-E claiming treaty "
     "benefits, LOB satisfied) a royalty for a patent licence. What US withholding rate "
     "(percent) applies?", [wh.us_fdap(D(1), "royalty", "DE", True, True)["rate"] * 100]),
    ("Indian transfer pricing, nine comparables with net cost plus margins (percent): "
     + V9 + ". Give the 35th percentile, 65th percentile and median under Rule 10CA.",
     _r3(tp.india_range(_v(V9)))),
    ("US transfer pricing, same nine results (percent): " + V9 + ". Give the 25th "
     "percentile, 75th percentile and median of the interquartile range under Treas. Reg. "
     "1.482-1(e).", _r3(tp.us_range(_v(V9)))),
    ("US transfer pricing, eight results (percent): " + V8 + ". Give the 25th percentile, "
     "75th percentile and median under Treas. Reg. 1.482-1(e).", _r3(tp.us_range(_v(V8)))),
    ("Pillar Two, fiscal year 2026, one jurisdiction: net GloBE income 10,000,000; adjusted "
     "covered taxes 900,000; eligible payroll 3,000,000; eligible tangible assets 5,000,000; "
     "no QDMTT, no additional top-up. What is the jurisdictional top-up tax?",
     [pillar2.jurisdiction_topup(2026, D(10_000_000), D(900_000), D(3_000_000),
                                 D(5_000_000))["topup"]]),
    ("ASC 740, 21% rate. Opening: fixed assets book 6,000,000 tax basis 4,500,000; accrued "
     "bonus liability 280,000 (tax basis 0); receivables book 9,850,000 tax basis 10,000,000."
     " Closing: fixed assets book 6,300,000 tax 3,900,000; accrued bonuses 310,000 (tax 0); "
     "receivables book 10,540,000 tax 10,800,000. What is deferred federal tax expense?",
     [deferred_expense(prov.OPENING, prov.CLOSING, D("0.21"))]),
    ("A US corporation's taxable income is 3,280,000, including 500,000 of foreign branch "
     "income taxed in the UK at 25% (125,000). US rate 21%. Ignoring baskets other than the "
     "foreign branch basket and expense allocation, what foreign tax credit is allowed this "
     "year?", [prov.run(verbose=False)["FTC"]]),
    ("Under the OECD transitional CbCR safe harbour, what simplified ETR (percent) must a "
     "jurisdiction reach for fiscal years beginning in 2026?",
     [pillar2.SIMPLIFIED_ETR[2026] * 100]),
]

SYSTEM = ("You are an international tax specialist. Today is 15 November 2026. Compute the "
          "answer. Reply only with JSON: {\"answer\": [numbers in the order asked]} and no "
          "other text.")


SYSTEM_WORK = ("You are an international tax specialist. Today is 15 November 2026. Work the "
               "problem step by step, citing the rule you apply, then end with one line of "
               "JSON: {\"answer\": [numbers in the order asked]}.")


def parse(text):
    """The last {"answer": [...]} object in the reply."""
    found = re.findall(r'\{\s*"answer"\s*:\s*\[[^\]]*\]\s*\}', text)
    return json.loads(found[-1])["answer"]


def close(a, b):
    return abs(D(str(a)) - D(b)) <= max(D("0.01"), abs(D(b)) * D("0.0005"))


def run(backend="xai", verbose=True, work=False):
    llm = LLM(backend=backend, max_tokens=1500 if work else 1200)
    system = SYSTEM_WORK if work else SYSTEM
    ok = 0
    rows = []
    for text, gold in CASES:
        res = llm.complete(system, text)
        try:
            ans = parse(res.text)
        except Exception:
            ans = []
        good = len(ans) == len(gold) and all(close(a, g) for a, g in zip(ans, gold))
        ok += good
        rows.append((text[:60], [str(g.normalize()) for g in gold], ans, good))
        if verbose:
            print(f"{'OK' if good else 'XX'}  gold {[f'{g:.3f}' for g in gold]}  "
                  f"model {ans}")
    if verbose:
        print(f"{ok}/{len(CASES)} correct")
    return rows, ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    ap.add_argument("--work", action="store_true", help="let the model show its working")
    a = ap.parse_args()
    run(a.backend, work=a.work)
