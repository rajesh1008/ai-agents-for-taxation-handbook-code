"""Taxpayer identifiers: patterns, validity rules and detection
(Chapter 45).

Each kind has a pattern and, where the issuer publishes one, a validity
rule: SSN area/group/serial ranges (SSA), ITIN middle digits (IRS Pub
1915), EIN campus prefixes (IRS), ABA routing prefixes and check digit,
PAN structure (Income Tax Department), Aadhaar's Verhoeff check digit,
GSTIN structure and check character, NINO prefixes and suffix (HMRC
NIM39110), IBAN mod 97 (ISO 13616) and card Luhn. A validity rule says
a number *could* have been issued. It never says it was.

Ambiguous shapes (nine bare digits, an account number) count only with
a context word nearby, and every span records how it was found.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Dict, Iterable, List, Optional

# ------------------------------------------------------------ validity
EIN_PREFIXES = {int(x) for x in (
    "10 12 60 67 50 53 01 02 03 04 05 06 11 13 14 16 21 22 23 25 34 51 "
    "52 54 55 56 57 58 59 65 30 32 35 36 37 38 61 15 24 40 44 94 95 80 "
    "90 33 39 41 42 43 46 48 62 63 64 66 68 71 72 73 74 75 76 77 85 86 "
    "87 88 91 92 93 98 99 20 26 27 45 47 81 82 83 84 31").split()}


def digits(s: str) -> str:
    return re.sub(r"\D", "", s)


def ssn_valid(s: str) -> bool:
    d = digits(s)
    if len(d) != 9:
        return False
    a, g, n = int(d[:3]), int(d[3:5]), int(d[5:])
    return a not in (0, 666) and a < 900 and g != 0 and n != 0


def itin_valid(s: str) -> bool:
    d = digits(s)
    if len(d) != 9 or d[0] != "9":
        return False
    m = int(d[3:5])
    return 50 <= m <= 65 or 70 <= m <= 88 or 90 <= m <= 92 or m >= 94


def ein_valid(s: str) -> bool:
    d = digits(s)
    return len(d) == 9 and int(d[:2]) in EIN_PREFIXES


def aba_valid(s: str) -> bool:
    d = digits(s)
    if len(d) != 9:
        return False
    p = int(d[:2])
    if not (0 <= p <= 12 or 21 <= p <= 32 or 61 <= p <= 72 or p == 80):
        return False
    w = (3, 7, 1) * 3
    return sum(int(c) * k for c, k in zip(d, w)) % 10 == 0


PAN_STATUS = set("ABCFGHJLPT")


def pan_valid(s: str) -> bool:
    return bool(re.fullmatch(r"[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z]", s))


_V_D = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
        [2, 3, 4, 0, 1, 7, 8, 9, 5, 6], [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
        [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
        [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
        [8, 7, 6, 5, 9, 3, 2, 1, 0, 4], [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]]
_V_P = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
        [5, 8, 0, 3, 7, 9, 6, 1, 4, 2], [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
        [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
        [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]]
_V_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def verhoeff_ok(num: str) -> bool:
    c = 0
    for i, ch in enumerate(reversed(num)):
        c = _V_D[c][_V_P[i % 8][int(ch)]]
    return c == 0


def verhoeff_digit(num: str) -> str:
    c = 0
    for i, ch in enumerate(reversed(num)):
        c = _V_D[c][_V_P[(i + 1) % 8][int(ch)]]
    return str(_V_INV[c])


def aadhaar_valid(s: str) -> bool:
    d = digits(s)
    return len(d) == 12 and d[0] not in "01" and verhoeff_ok(d)


_B36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def gstin_check(s14: str) -> str:
    t = 0
    for i, ch in enumerate(s14):
        v = _B36.index(ch) * (2 if i % 2 else 1)
        t += v // 36 + v % 36
    return _B36[(36 - t % 36) % 36]


def gstin_valid(s: str) -> bool:
    if not re.fullmatch(r"\d{2}[A-Z0-9]{10}[1-9A-Z][A-Z][0-9A-Z]", s):
        return False
    return 1 <= int(s[:2]) <= 38 and pan_valid(s[2:12]) and \
        gstin_check(s[:14]) == s[14]


_NINO_BAD = {"BG", "GB", "KN", "NK", "NT", "TN", "ZZ"}


def nino_valid(s: str) -> bool:
    t = re.sub(r"\s", "", s.upper())
    if not re.fullmatch(r"[A-Z]{2}\d{6}[A-D]", t):
        return False
    p = t[:2]
    return (p[0] not in "DFIQUV" and p[1] not in "DFIQUVO"
            and p not in _NINO_BAD)


def iban_valid(s: str) -> bool:
    t = re.sub(r"\s", "", s.upper())
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", t):
        return False
    r = t[4:] + t[:4]
    n = "".join(str(_B36.index(c)) for c in r)
    return int(n) % 97 == 1


def luhn_ok(s: str) -> bool:
    d = digits(s)
    tot = 0
    for i, ch in enumerate(reversed(d)):
        v = int(ch) * (2 if i % 2 else 1)
        tot += v - 9 if v > 9 else v
    return len(d) >= 13 and tot % 10 == 0


# ------------------------------------------------------------ detection
@dataclass
class Span:
    kind: str
    start: int
    end: int
    value: str
    how: str          # pattern, valid, context, record, model
    valid: Optional[bool] = None

    def as_dict(self):
        return asdict(self)


CTX = {
    "SSN": r"\b(?:ssn|social security|soc\.? sec|taxpayer id|tin)\b",
    "ROUTING": r"\b(?:routing|aba|rtn|transit)\b",
    "ACCOUNT": r"\b(?:account|acct|a/c|checking|savings)\b",
    "AADHAAR": r"\b(?:aadhaar|aadhar|uid)\b",
    "UTR": r"\b(?:utr|unique taxpayer reference|self assessment)\b",
}


def _near(text: str, start: int, rx: str, window: int = 40) -> bool:
    return re.search(rx, text[max(0, start - window):start], re.I) is not None


def _add(out, kind, m, how, valid, grp=0):
    out.append(Span(kind, m.start(grp), m.end(grp), m.group(grp), how,
                    valid))


def detect(text: str, context: bool = True) -> List[Span]:
    """Pattern, validity and context detection. Returns non-overlapping
    spans, longest first. context=False drops the context rule for
    ambiguous shapes (the ablation in Section 45.2)."""
    out: List[Span] = []
    for m in re.finditer(r"(?<![\w-])(\d{3})[- ](\d{2})[- ](\d{4})(?![\w-])",
                         text):
        v = m.group(0)
        if itin_valid(v):
            _add(out, "ITIN", m, "valid", True)
        elif ssn_valid(v):
            _add(out, "SSN", m, "valid", True)
    for m in re.finditer(r"(?<![\w-])(\d{2})-(\d{7})(?![\w-])", text):
        if ein_valid(m.group(0)):
            _add(out, "EIN", m, "valid", True)
    for m in re.finditer(r"(?<![\w-])\d{9}(?![\w-])", text):
        v = m.group(0)
        if aba_valid(v) and (not context or _near(text, m.start(),
                                                  CTX["ROUTING"])):
            _add(out, "ROUTING", m, "context", True)
        elif context and _near(text, m.start(), CTX["SSN"]) and \
                (ssn_valid(v) or itin_valid(v)):
            _add(out, "ITIN" if itin_valid(v) else "SSN", m, "context",
                 True)
    for m in re.finditer(r"(?<![\w-])\d{6,17}(?![\w-])", text):
        if context and _near(text, m.start(), CTX["ACCOUNT"]):
            _add(out, "ACCOUNT", m, "context", None)
    for m in re.finditer(r"(?<![\w-])(?:\d{4}[ -]){3}\d{1,4}(?![\w-])", text):
        if luhn_ok(m.group(0)):
            _add(out, "CARD", m, "valid", True)
    for m in re.finditer(r"(?<![\w-])\d{4} ?\d{4} ?\d{4}(?![\w-])", text):
        if aadhaar_valid(m.group(0)) and (not context or _near(
                text, m.start(), CTX["AADHAAR"], 60) or " " in m.group(0)):
            _add(out, "AADHAAR", m, "valid", True)
    for m in re.finditer(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z][A-Z][0-9A-Z]\b",
                         text):
        if gstin_valid(m.group(0)):
            _add(out, "GSTIN", m, "valid", True)
    for m in re.finditer(r"\b[A-Z]{5}\d{4}[A-Z]\b", text):
        if pan_valid(m.group(0)):
            _add(out, "PAN", m, "valid", True)
    for m in re.finditer(r"\b[A-Z]{2} ?\d{2} ?\d{2} ?\d{2} ?[A-D]\b", text):
        if nino_valid(m.group(0)):
            _add(out, "NINO", m, "valid", True)
    for m in re.finditer(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b",
                         text):
        if iban_valid(m.group(0)):
            _add(out, "IBAN", m, "valid", True)
    for m in re.finditer(r"(?<![\w-])\d{5} ?\d{5}(?![\w-])", text):
        if context and _near(text, m.start(), CTX["UTR"], 60):
            _add(out, "UTR", m, "context", None)
    for m in re.finditer(r"\b[\w.+-]+@[\w-]+\.[\w.-]*\w\b", text):
        _add(out, "EMAIL", m, "pattern", None)
    for m in re.finditer(r"(?<![\w-])\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?![\w-])",
                         text):
        _add(out, "PHONE", m, "pattern", None)
    return _resolve(out)


# Public numbers of tax authorities are not personal data. The firm
# keeps this list; anything on it is never flagged as a PHONE.
PUBLIC_NUMBERS = {"8008291040", "8008290922", "8008294933", "8669554525",
                  "8008294059", "8008290433"}


def _resolve(spans: List[Span]) -> List[Span]:
    spans = [s for s in spans if not (s.kind == "PHONE" and
                                      digits(s.value) in PUBLIC_NUMBERS)]
    spans = sorted(spans, key=lambda s: (s.start, -(s.end - s.start)))
    kept: List[Span] = []
    for s in spans:
        if kept and s.start < kept[-1].end:
            continue
        kept.append(s)
    return kept


def detect_record(text: str, record: Dict[str, Iterable[str]]) -> List[Span]:
    """Find values the firm already holds for this client (names,
    addresses, dates of birth, identifiers) wherever they appear. The
    record is the best name detector a firm has: it knows who the
    client is."""
    out = []
    for kind, values in record.items():
        for v in values:
            if not v or len(v) < 2:
                continue
            for m in re.finditer(r"(?<!\w)" + re.escape(v) + r"(?!\w)",
                                 text, re.I):
                out.append(Span(kind, m.start(), m.end(), m.group(0),
                                "record", None))
    return out


def detect_all(text: str, record: Optional[Dict[str, Iterable[str]]] = None,
               context: bool = True) -> List[Span]:
    spans = detect(text, context=context)
    if record:
        spans += detect_record(text, record)
    return _resolve(spans)


# ------------------------------------------------- version 2: messy text
# Written after reading version 1's misses on the messy set (seed 46):
# identifiers written bare, with spaces or dots, broken across a line,
# or with one digit read as a letter by OCR.
OCR_DIGIT = {"O": "0", "o": "0", "l": "1", "I": "1", "S": "5", "B": "8"}


def normalise(text: str):
    """Return (clean, back) where clean[i] came from text[back[i]].
    Letters that OCR confuses with digits become digits when both
    neighbours are digits or separators inside a digit run; a line
    break inside a digit run is dropped."""
    out, back = [], []
    n = len(text)

    def dig(j):
        return 0 <= j < n and (text[j].isdigit())

    def lone_letter(i):
        """The letter is the only letter in its run of letters and
        digits, and the run has a digit. A PAN or GSTIN,
        with several letters, is left alone."""
        a = i
        while a > 0 and text[a - 1].isalnum():
            a -= 1
        b = i + 1
        while b < n and text[b].isalnum():
            b += 1
        tok = text[a:b]
        return sum(c.isalpha() for c in tok) == 1 and \
            sum(c.isdigit() for c in tok) >= 1

    for i, ch in enumerate(text):
        if ch in OCR_DIGIT and not lone_letter(i):
            out.append(ch)
            back.append(i)
            continue
        lead = (i == 0 or not text[i - 1].isalnum()) and dig(i + 1) and \
            dig(i + 2)
        trail = i >= 2 and dig(i - 1) and dig(i - 2) and \
            (i + 1 == n or not text[i + 1].isalnum())
        if ch in OCR_DIGIT and trail:
            out.append(OCR_DIGIT[ch])
            back.append(i)
            continue
        if ch in OCR_DIGIT and (lead or dig(i - 1) or (
                i >= 2 and text[i - 1] in "-. " and dig(i - 2))) and \
                (dig(i + 1) or (text[i + 1:i + 2] in ("-", ".", " ")
                                and dig(i + 2))):
            out.append(OCR_DIGIT[ch])
            back.append(i)
            continue
        if ch == "\n" and (dig(i - 1) or text[i - 1:i] in ("-", " ")) and \
                dig(i + 1):
            continue
        out.append(ch)
        back.append(i)
    back.append(n)
    return "".join(out), back


RUN = re.compile(r"(?<![\w.-])\d+(?:[ .-]\d+){0,5}(?![\w-]|\.\d)")


def _classify(d: str, text: str, start: int) -> Optional[str]:
    near = lambda k, w=50: _near(text, start, CTX[k], w)  # noqa: E731
    if len(d) == 9:
        if aba_valid(d) and near("ROUTING"):
            return "ROUTING"
        if itin_valid(d):
            return "ITIN"
        if near("SSN") and ssn_valid(d):
            return "SSN"
        if ein_valid(d) and re.search(r"\b(?:ein|employer id|tin)\b",
                                      text[max(0, start - 50):start], re.I):
            return "EIN"
    if len(d) == 12 and aadhaar_valid(d) and near("AADHAAR", 60):
        return "AADHAAR"
    if len(d) == 10 and near("UTR", 60):
        return "UTR"
    if 6 <= len(d) <= 17 and near("ACCOUNT") and d not in PUBLIC_NUMBERS:
        return "ACCOUNT"
    return None


def detect_v2(text: str) -> List[Span]:
    clean, back = normalise(text)
    spans = detect(clean)
    taken = [(s.start, s.end) for s in spans]
    for m in RUN.finditer(clean):
        a, b = m.start(), m.end()
        groups = re.split(r"[ .-]", m.group(0))
        if len(groups) > 1 and len(groups[-1]) <= 2 and \
                len(groups[-2]) > 3:
            b -= len(groups[-1]) + 1     # "...6387 1" is a box number
        kind = _classify(digits(clean[a:b]), clean, a)
        if kind:
            spans.append(Span(kind, a, b, clean[a:b], "run", None))
    spans += _alnum_windows(clean)
    for m in re.finditer(r"\b[A-Z]{2}\d{2}(?:[ .]?[A-Z0-9]{2,4}){3,8}\b",
                         clean):
        if iban_valid(re.sub(r"[ .]", "", m.group(0))) and not any(
                a < m.end() and m.start() < b for a, b in taken):
            spans.append(Span("IBAN", m.start(), m.end(), m.group(0),
                              "run", True))
    out = []
    for s in spans:
        a, b = back[s.start], back[s.end - 1] + 1
        out.append(Span(s.kind, a, b, text[a:b], s.how, s.valid))
    # OCR reading is ambiguous: "53B" may be a NINO's suffix letter or
    # a misread 8. Detect on the text as written too, and keep both.
    out += detect(text) + _alnum_windows(text)
    # A truncated SSN (T.D. 9861 allows XXX-XX-1234 on employee W-2
    # copies) is still an identifier, of lower sensitivity.
    for m in SSN_TRUNC.finditer(text):
        out.append(Span("SSN_LAST4", m.start(), m.end(), m.group(0),
                        "truncated", True))
    return _resolve(out)


SSN_TRUNC = re.compile(r"(?<![\w*])(?:XXX|xxx|\*{3})[- ](?:XX|xx|\*{2})"
                       r"[- ]\d{4}(?!\d)")


ALNUM_RUN = re.compile(r"[A-Z0-9]+(?:[ .\n][A-Z0-9]+)*")
WINDOWS = (("GSTIN", 15, gstin_valid), ("IBAN", 22, iban_valid),
           ("PAN", 10, pan_valid), ("NINO", 9, nino_valid))


def _alnum_windows(clean: str) -> List[Span]:
    """PAN, GSTIN, NINO and IBAN written with spaces or a line break:
    join the pieces and test every window that starts and ends on a
    piece boundary. The validity rules keep this from firing on
    ordinary capitals."""
    out = []
    for m in ALNUM_RUN.finditer(clean):
        pieces = [(x.start() + m.start(), x.end() + m.start())
                  for x in re.finditer(r"[A-Z0-9]+", m.group(0))]
        if len(pieces) < 2:
            continue
        for i in range(len(pieces)):
            comp = ""
            for j in range(i, len(pieces)):
                comp += clean[pieces[j][0]:pieces[j][1]]
                for kind, n, ok in WINDOWS:
                    if len(comp) == n and ok(comp):
                        a, b = pieces[i][0], pieces[j][1]
                        out.append(Span(kind, a, b, clean[a:b], "run",
                                        True))
                if len(comp) > 22:
                    break
    return out


def detect_all_v2(text, record=None):
    spans = detect_v2(text)
    if record:
        spans += detect_record(text, record)
    return _resolve(spans)
