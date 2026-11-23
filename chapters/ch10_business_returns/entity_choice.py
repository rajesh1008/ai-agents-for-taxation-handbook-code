"""Tomas Reyes: does an S corporation election pay? Federal, one year, 2025 law.

Synthetic household: Tomas and Lucia Reyes, married filing jointly; Lucia's W-2 wages $41,200;
one child (Mateo, 6). Business profit before owner pay from the 2025 Schedule C ($67,292), then
two what-if profits. Salaries are assumptions a person must support with evidence.

Run from code/:  python -m chapters.ch10_business_returns.entity_choice
"""
from levy.core.money import D
from levy.entities.compare import Assumptions, compare

CASES = [(D(67292), D(48000)), (D(120000), D(55000)), (D(200000), D(65000))]


def run(verbose=True):
    out = {}
    for profit, salary in CASES:
        a = Assumptions(spouse_wages=D(41200), ctc_children=1, salary=salary)
        r = compare(profit, a)
        out[profit] = r
        if verbose:
            print(f"\nProfit before owner pay {profit:,}; S/C salary {salary:,}")
            print(f"  {'':<16}{'AGI':>9}{'QBI':>8}{'inc tax':>9}{'SE/FICA':>9}{'corp':>8}"
                  f"{'NIIT':>6}{'extra':>7}{'TOTAL':>9}")
            for k, v in r.items():
                print(f"  {k:<16}{v['agi']:>9,}{v['qbi']:>8,}{v['income_tax']:>9,}"
                      f"{v['se_or_fica']:>9,}{v['corp_tax']:>8,}{v['niit']:>6,}"
                      f"{v['extra_cost']:>7,}{v['total']:>9,}")
    return out


if __name__ == "__main__":
    run()
