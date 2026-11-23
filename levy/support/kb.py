"""The reject knowledge base: IRS business-rule pages saved in a
chapter's sources/, split into articles by their ===== headers."""
import re
from pathlib import Path


def load(path):
    text = Path(path).read_text()
    parts = re.split(r"^===== (\S+)[^\n]*\n", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip()
            for i in range(1, len(parts) - 1, 2)}


# Codes such as IND-031-04 and R0000-504-02, and F8962-070, which
# has no two-digit suffix (the first version required one and
# silently retrieved nothing for it).
CODE = re.compile(
    r"\b(?:[A-Z]\d{4}|IND|F\d{4}[A-Z]?)-\d{3}(?:-\d{2})?\b")


def codes_in(text):
    return sorted(set(CODE.findall(text)))


def retrieve(kb, ticket):
    """Articles for every code in the ticket, plus the AGI FAQ when
    the code is a prior-year AGI or PIN mismatch."""
    out = {}
    for c in codes_in(ticket):
        if c in kb:
            out[c] = kb[c]
        if c.startswith(("IND-031", "IND-032")) and "AGI-FAQ:" in kb:
            out["AGI-FAQ"] = kb["AGI-FAQ:"]
    return out
