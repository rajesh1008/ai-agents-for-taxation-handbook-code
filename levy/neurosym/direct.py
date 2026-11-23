"""Baseline: ask the model for the tax directly."""
from __future__ import annotations

import re
from decimal import Decimal
from typing import Optional

DIRECT_FACTS = (
    "Use 2025 US federal rules: standard deduction single/MFS $15,750, MFJ $31,500, "
    "HOH $23,625; additional amount for age 65 or blindness $1,600 each if married, "
    "$2,000 if unmarried; a dependent's basic standard deduction is the greater of "
    "$1,350 or earned income plus $450. Ordinary brackets are 10%, 12%, 22%, 24%, "
    "32%, 35% and 37%. Qualified dividends are taxed at 0% up to taxable income of "
    "$48,350 (single/MFS), $96,700 (MFJ) or $64,750 (HOH), then 15%.")


def direct_prompt(text: str, variant: int = 0) -> str:
    ask = ["Compute the income tax on Form 1040 line 16. Keep the working to at most six short lines, then end with a line 'ANSWER: <dollars>'.",
           "As a careful tax preparer, work out line 16 of Form 1040 step by step and finish with 'ANSWER: <dollars>'."][variant]
    return f"{DIRECT_FACTS}\n\nCase:\n{text}\n\n{ask}\n"


def read_answer(raw: str) -> Optional[Decimal]:
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S)
    m = re.findall(r"ANSWER:\s*\$?\s*([\d,]+(?:\.\d+)?)", raw)
    if not m:
        return None
    return Decimal(m[-1].replace(",", "")).quantize(Decimal(1))


def direct_answer(llm, text: str, variant: int = 0):
    res = llm.complete("You are a tax preparer.", direct_prompt(text, variant))
    return read_answer(res.text)
