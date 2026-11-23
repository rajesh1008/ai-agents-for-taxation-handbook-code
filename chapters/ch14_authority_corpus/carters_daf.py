"""Emily Carter's question: does a $12,000 gift to a donor-advised fund in
December 2026 lower the Carters' 2026 tax?  Two answers: one from the corpus
Levy v0 had (the 2023 edition of the Code), one from the versioned corpus.

    python -m chapters.ch14_authority_corpus.carters_daf

Inputs are 2025 amounts reused as a 2026 estimate (stated, not predicted).
2026 standard deduction and brackets: Rev. Proc. 2025-32.
"""
from datetime import date

from levy.core.money import D, whole_dollars
from levy.corpus.versions import NoVersion

from .build_corpus import build
from .two_clocks import salt_cap

AGI = D("312719")                    # 2025 AGI, used as the 2026 estimate
SALT_PAID = D("6480.00") + D("12361.91")
MORTGAGE = D("8950.00")
CASH_TO_CHARITIES = D("1450.00")     # cash to public charities
DAF = D("12000.00")
STD_2026_MFJ = D("32200")            # Rev. Proc. 2025-32
MARGINAL = D("0.24")                 # 2026 MFJ 24% band: 211,400 to 403,550


def schedule_a(salt_cap_amt, charity, floor_rate):
    salt = min(whole_dollars(SALT_PAID), salt_cap_amt)
    floor = AGI * floor_rate
    allowed = max(D(0), charity - floor)
    return salt + whole_dollars(MORTGAGE) + whole_dollars(allowed), floor


def answer(c, known: date, year=2026):
    yb = date(year, 1, 1)
    cap, _ = salt_cap(c, year, known)
    try:
        c.lookup("us/irc/170/b/1/I", yb, known)
        floor_rate = D("0.005")
    except NoVersion:
        floor_rate = D(0)
    try:
        p = c.lookup("us/irc/170/p", yb, known)
        nonitemizer_cap = D(2000) if "2,000" in p.text else D(0)
    except NoVersion:
        nonitemizer_cap = D(0)

    def best(charity_cash, daf):
        sched_a, floor = schedule_a(cap, charity_cash + daf, floor_rate)
        std = STD_2026_MFJ + min(charity_cash, nonitemizer_cap)   # DAF gifts never count
        return max(sched_a, std), sched_a, std, floor

    without = best(CASH_TO_CHARITIES, D(0))
    with_daf = best(CASH_TO_CHARITIES, DAF)
    saved = (with_daf[0] - without[0]) * MARGINAL
    return {"salt_cap": cap, "floor_rate": floor_rate, "floor": without[3],
            "nonitemizer_cap": nonitemizer_cap, "without": without[:3],
            "with_daf": with_daf[:3], "tax_saved": saved.quantize(D("0.01"))}


def stale_corpus():
    """What Levy v0 had: the 2023-edition texts, with no dates at all.

    Owen's Part I lab loaded the 2023 edition and treated whatever it said as
    the law for every year. That is the mistake this chapter fixes.
    """
    import json
    from levy.corpus.corpus import Corpus
    from .build_corpus import HERE, GOVINFO_2023, RETRIEVED
    t = json.loads((HERE / "statute_text.json").read_text(encoding="utf-8"))
    c = Corpus()
    for sec, key, n in (("§ 164(b)", "164b_2023", 164), ("§ 170", "170p_2023", 170)):
        c.ingest("us-code", sec, t[key], enacted=date(1900, 1, 1),
                 first_year_begins=date(1900, 1, 1), last_year_begins=None,
                 enacted_by="(undated)", url=GOVINFO_2023.format(n=n), retrieved=RETRIEVED)
    return c


def run(verbose=True):
    stale = answer(stale_corpus(), known=date(2026, 11, 16))
    now = answer(build(), known=date(2026, 11, 16))
    if verbose:
        for name, a in (("v0 corpus (2023 edition, no dates)", stale),
                        ("versioned corpus (16 Nov 2026)", now)):
            print(name)
            print(f"  SALT cap {a['salt_cap']:,}; 0.5% floor {a['floor_rate'] > 0} "
                  f"({a['floor']:,.2f}); non-itemizer cap {a['nonitemizer_cap']:,}")
            w, s, st = a["without"]
            print(f"  without DAF: deduction {w:,} (Sch A {s:,}, standard {st:,})")
            w, s, st = a["with_daf"]
            print(f"  with DAF:    deduction {w:,} (Sch A {s:,}, standard {st:,})")
            print(f"  tax saved by the gift at 24%: ${a['tax_saved']:,}\n")
    return stale, now


if __name__ == "__main__":
    run()
