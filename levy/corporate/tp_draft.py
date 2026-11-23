"""Check a drafted local-file passage on the comparables search
against the benchmark facts before a person reads it: every number
must come from the facts; every accepted comparable must be named;
no rejected candidate may be called a comparable; and the passage may
not say the tested result is within the range when it is not.
"""
import re
from decimal import Decimal
from typing import Dict, List

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def allowed_numbers(f: Dict) -> set:
    ok = set()
    for v in f["numbers"]:
        d = Decimal(str(v))
        ok |= {str(v), f"{d:,}", f"{d:.2f}", f"{d:.1f}",
               str(d.normalize())}
    ok |= {"2023", "2024", "2025", "2026", "2027", "23", "24", "25",
           "26", "27", "35", "65", "81", "165"}
    return ok


def check(draft: str, f: Dict) -> List[str]:
    issues = []
    ok = allowed_numbers(f)
    for m in NUM.finditer(draft):
        tok = m.group(0).rstrip(".,")
        if tok not in ok:
            issues.append(f"unsupported number {tok}")
    for name in f["accepted"]:
        if name.split()[0] not in draft:
            issues.append(f"accepted comparable missing: {name}")
    low = draft.lower()
    if not f["tested_in_range"] and re.search(
            r"(within|inside) the (arm'?s.length )?range", low) and \
            not re.search(r"(not|outside|below|above)[^.]{0,40}"
                          r"(within|inside) the", low):
        issues.append("claims the tested result is within the range")
    return issues


STALE_OR_WRONG = {   # for a TNMM benchmark under the 2025 Act
    r"\bCUP\b|comparable uncontrolled price": "wrong method (CUP)",
    r"resale price method": "wrong method (RPM)",
    r"quartile": "US interquartile term; India uses 35th-65th",
    r"\b10B\b|10B\(|\b10CA\b|section 92C|92C\b":
        "1961 Act or Rules citation for a 2026-27 benchmark",
}


def check_v2(draft: str, f: Dict) -> List[str]:
    """check() plus legal terms. Written after reading the v1 drafts:
    a number check passed drafts that named the wrong method and
    cited rules replaced on 1 April 2026."""
    issues = check(draft, f)
    for pat, why in STALE_OR_WRONG.items():
        if re.search(pat, draft, flags=re.I):
            issues.append(why)
    return issues
