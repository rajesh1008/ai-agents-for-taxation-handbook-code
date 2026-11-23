"""An independent second reader: patterns, no model.

Agreement between two phrasings of one prompt to one model is weak evidence,
because both share the model's misreadings. This reader shares nothing with
the model. It is written for Ashgrove's template cases and would fail on real
client emails; its purpose is to show what an independent path adds, and to
be honest about what it cannot read (it abstains when unsure).
"""
from __future__ import annotations

import re
from typing import Dict, Optional

AMT = r"\$([\d,]+)"


def _amt(s: str) -> int:
    return int(s.replace(",", ""))


def read(text: str) -> Optional[Dict]:
    t = text
    if "file a joint return" in t:
        status = "mfj"
    elif "file separate returns" in t:
        status = "mfs"
    elif "head of household" in t:
        status = "hoh"
    elif "is single" in t:
        status = "single"
    else:
        return None
    wages = [_amt(m) for m in re.findall(AMT + r" in wages", t)]
    wages += [_amt(m) for m in re.findall(r"earned " + AMT + r" from", t)]
    wages += [_amt(m) for m in re.findall(r"wages of " + AMT, t)]
    wages += [_amt(m) for m in re.findall(r"reporting " + AMT + r" of wages", t)]
    if not wages:
        return None
    m = re.search(AMT + r" of taxable interest", t)
    interest = _amt(m.group(1)) if m else 0
    m = re.search(r"ordinary dividends of " + AMT + r", of which " + AMT, t)
    div, qd = (_amt(m.group(1)), _amt(m.group(2))) if m else (0, 0)
    ages = [int(a) for a in re.findall(r"(?:turned|was) (\d{2})\b", t)]
    boxes = sum(1 for a in ages if a >= 65)
    dep = bool(re.search(r"claim \w+ as a dependent", t))
    return dict(filing_status=status, wages=sum(wages), taxable_interest=interest,
                ordinary_dividends=div, qualified_dividends=qd,
                age65_or_blind_boxes=boxes, can_be_claimed_as_dependent=dep)
