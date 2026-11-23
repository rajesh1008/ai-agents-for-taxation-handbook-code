"""Checks on an expert's draft reply, built after Experiment 4."""
import re

FOREIGN = re.compile(
    r"\bStep [1-5]\b|Fillable Forms|Click here to add|"
    r"E-File Your Tax Return|Payment Options", re.I)
DECISION = re.compile(
    r"\b(you|she|he) (can|should|may|gets? to) claim\b|"
    r"\bgo ahead and (file|claim)\b|\busually the parent\b|"
    r"\byou (should|need to) (file jointly|file separately|itemi[sz]e)",
    re.I)
NUMBER = re.compile(r"\b\d{3}-\d{3}-\d{4}\b|\$?\d[\d,]*(?:\.\d+)?")
META = re.compile(
    r"\((?:word count:\s*)?\d+ words?\)|\(word count:\s*\d+\)|"
    r"^\s*(?:\*\*reply:\*\*|here'?s an? (?:suggested|draft)[^\n]*)",
    re.I | re.M)
FORM = re.compile(r"\b(?:Form|Publication|Pub\.?)\s+\d+[A-Z-]*", re.I)


def meta_text(text):
    """Notes to the expert left in the draft: a preamble or a word
    count, which would be sent to the customer if not deleted."""
    return [m.group(0).strip() for m in META.finditer(text)]


def foreign_steps(text):
    """Screens and wording from another product's instructions."""
    return sorted(set(m.group(0) for m in FOREIGN.finditer(text)))


def decisions(text):
    return [m.group(0) for m in DECISION.finditer(text)]


def unsupported_numbers(text, sources):
    """Numbers in the draft found in neither the ticket nor the
    articles. Small counts (1 to 12), form and publication numbers
    and meta text are ignored."""
    have = set(n.replace(",", "") for n in NUMBER.findall(sources))
    text = FORM.sub(" ", META.sub(" ", text))
    out = []
    for n in NUMBER.findall(text):
        k = n.replace(",", "").lstrip("$")
        if k.isdigit() and int(k) <= 12:
            continue
        if n.replace(",", "") not in have and k not in have:
            out.append(n)
    return out
