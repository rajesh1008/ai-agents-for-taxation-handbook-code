"""Lab 3: which law governs the 2025 single standard deduction?

Two genuine authorities disagree because one superseded the other.
Sources (checked 15 Nov 2026 IST): Rev. Proc. 2024-40 s.3.15 set
$15,000; Public Law 119-21 (enacted 4 July 2025) set $15,750 for 2025.
The 'blog' entry stands in for any commentary repeating 2024's $14,600.
"""
from datetime import date
from levy.core.authority import (Authority, AuthorityKind as K,
                                 Provision, resolve, period_for)

REV_PROC = Authority("Rev. Proc. 2024-40", K.BINDING_GUIDANCE, "US",
                     date(2024, 10, 22))
OBBBA = Authority("Pub. L. 119-21 (amending IRC s.63(c))", K.STATUTE,
                  "US", date(2025, 7, 4))
BLOG = Authority("a 2024 tax blog post", K.COMMENTARY, "US",
                 date(2024, 3, 1))

KEY = "standard_deduction.single"
PROVISIONS = [
    Provision(KEY, "TY2025", 15000, REV_PROC),
    Provision(KEY, "TY2025", 15750, OBBBA),
    Provision(KEY, "TY2025", 14600, BLOG),
]


def main():
    for as_of in (date(2025, 6, 1), date(2026, 2, 1)):
        print(resolve(PROVISIONS, KEY, "TY2025", as_of).explain())
    sale = date(2026, 3, 20)
    print(f"A sale on {sale}: " + ", ".join(
        f"{j} {period_for(sale, j)}" for j in ("US", "IN", "UK", "AU")))


if __name__ == "__main__":
    main()
