"""Section 199A qualified business income deduction, below the threshold only.

2025 thresholds (Rev. Proc. 2024-40 s.3.27): $394,600 joint, $197,300 others. From 2026
(Pub. L. 119-21 s.70105) the phase-in range widens to $150,000 / $75,000 and an active
business with at least $1,000 of QBI gets a minimum $400 deduction; 2026 thresholds $403,500 /
$201,750 (2026 draft Form 8995 instructions). 2027 (Rev. Proc. 2026-35 s.3.28):
thresholds $416,600 joint and $208,300 others; minimum deduction $415 for $1,030 of QBI. Above the threshold the wage and property limits
and the SSTB rules apply; this module raises OutOfScope rather than guess.
"""
from decimal import Decimal

from ..core.money import D, ZERO, whole_dollars
from ..rules.ty2025 import OutOfScope

THRESHOLD = {(2025, True): D(394600), (2025, False): D(197300),
             (2026, True): D(403500), (2026, False): D(201750),
             (2027, True): D(416600), (2027, False): D(208300)}
MINIMUM = {2026: (D(1000), D(400)), 2027: (D(1030), D(415))}   # (QBI floor, deduction)


def deduction(qbi: Decimal, taxable_before_qbi: Decimal, net_capital_gain: Decimal = ZERO,
              joint: bool = True, year: int = 2025, active: bool = True) -> Decimal:
    if taxable_before_qbi > THRESHOLD[(year, joint)]:
        raise OutOfScope("QBI above threshold: W-2 wage/UBIA and SSTB limits not modelled")
    if qbi <= 0:
        return ZERO
    d = min(qbi * D("0.20"), (taxable_before_qbi - net_capital_gain) * D("0.20"))
    d = max(ZERO, d)
    if year in MINIMUM and active and qbi >= MINIMUM[year][0]:
        d = max(d, MINIMUM[year][1])
    return whole_dollars(d)
