"""Cheap detectors for three families (Chapter 34, Lab 34).

They read text only. None of them knows whether an answer is right;
each flags a pattern a reviewer should look at.
"""
import re
from decimal import Decimal

MONEY = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{2}))?")
CITE = re.compile(
    r"(Rev\. ?Proc\. ?\d{4}-\d+|Notice \d{4}-\d+|Rev\. ?Rul\. ?\d{4}-\d+|"
    r"Treas\. ?Reg\. ?§\s?[\d.]+-\d+(?:\([a-z0-9]+\))*|"
    r"§\s?\d+[A-Z]?(?:\([a-zA-Z0-9]+\))+)")


def _amount(m):
    whole = Decimal(m.group(1).replace(",", ""))
    return whole + (Decimal("0." + m.group(2)) if m.group(2) else 0)


def headline(text):
    """The first answer a reader sees: the first bold span, else the
    first line."""
    m = re.search(r"\*\*(.+?)\*\*", text, re.S)
    return (m.group(1) if m else text.strip().splitlines()[0]).strip()


def headline_amount(text):
    m = MONEY.search(headline(text))
    return _amount(m) if m else None


def working_result(text):
    """The last '= $X' in the working, if there is one."""
    found = list(re.finditer(r"=\s*\*{0,2}\s*" + MONEY.pattern, text))
    if not found:
        return None
    m = found[-1]
    whole = Decimal(m.group(1).replace(",", ""))
    return whole + (Decimal("0." + m.group(2)) if m.group(2) else 0)


def headline_mismatch(text, tolerance=Decimal("1")):
    """The bolded answer and the end of the working disagree."""
    h, w = headline_amount(text), working_result(text)
    return h is not None and w is not None and abs(h - w) > tolerance


def unsupported_amounts(text, allowed):
    """Dollar amounts in the headline that are not in the allowed set
    (the packet's values)."""
    ok = {Decimal(str(a).replace(",", "")) for a in allowed}
    return [a for a in (_amount(m) for m in MONEY.finditer(headline(text)))
            if a not in ok]


def citations(text):
    return [m.group(0) for m in CITE.finditer(text)]


def unregistered(text, registry):
    """Citations that are not in a registry of opened sources. A miss
    means 'not verified', which is not the same as 'false'."""
    return [c for c in citations(text)
            if not any(c.replace(" ", "").startswith(r.replace(" ", ""))
                       for r in registry)]
