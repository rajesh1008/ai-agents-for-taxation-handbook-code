"""Owner-side calculations for Chapter 10: a partnership K-1 projection, 2026 estimated tax
for Tomas, and retirement plan room. Synthetic.

Run from code/:  python -m chapters.ch10_business_returns.owners
"""
from levy.core.money import D
from levy.entities.estimates import instalments, required_annual
from levy.entities.k1 import partnership

# Casa Reyes North LLC: projected first full year (2027) if Tomas and his sister Ines open a
# second location as a two-member LLC (a partnership). 60/40 profits; Ines manages it for a
# guaranteed payment of $48,000.
NORTH = partnership(D(150000), {"Ines": D(48000)}, {"Tomas": D("0.6"), "Ines": D("0.4")})


def run(verbose=True):
    # Tomas and Lucia: 2025 total federal tax 13,998 (income tax 4,490 + SE tax 9,508; from
    # entity_choice), AGI 103,738; 2026 estimate 15,200; Lucia's 2026 withholding 2,900.
    req, rule = required_annual(D(15200), D(13998), D(103738))
    plan = instalments(req, D(2900), 2026)
    if verbose:
        print("Casa Reyes North LLC K-1s (projection):")
        for p, k in NORTH.items():
            print(f"  {p:<6}", {a: f"{b:,}" for a, b in k.items()})
        print(f"2026 required annual payment {req:,} ({rule}); less withholding 2,900:")
        for d, a in plan:
            print(f"  {d:%a %d %b %Y}  {a:>7,}")
    return NORTH, req, plan


if __name__ == "__main__":
    run()
