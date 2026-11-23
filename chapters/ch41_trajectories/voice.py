"""A crude stand-in for speech recognition (Chapter 41).

No audio is involved. The client's reply is turned into what a
transcript of speech typically looks like: numbers as words, no
currency symbols or commas, lower case, little punctuation. One reply
in three (chosen by a hash of its text, so reruns agree) also has its
first "-teen" number misheard as the matching "-ty" number, the
confusion speech recognisers are known for between, say, "fifteen"
and "fifty". The simulator never sees the transform; it hears its own
words, so if the agent reads a figure back, the client can correct it.
"""
import hashlib
import re

ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven",
        "eight", "nine", "ten", "eleven", "twelve", "thirteen",
        "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
        "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty",
        "seventy", "eighty", "ninety"]
TEEN_TY = {"thirteen": "thirty", "fourteen": "forty",
           "fifteen": "fifty", "sixteen": "sixty",
           "seventeen": "seventy", "eighteen": "eighty",
           "nineteen": "ninety"}


def words(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        r = n % 100
        return ONES[n // 100] + " hundred" + ("" if r == 0 else
                                              " " + words(r))
    if n < 1_000_000:
        r = n % 1000
        return words(n // 1000) + " thousand" + ("" if r == 0 else
                                                 " " + words(r))
    return str(n)


def _num(m):
    s = m.group(0).replace("$", "").replace(",", "")
    try:
        return words(int(float(s)))
    except ValueError:
        return s


def _spoken(text: str) -> str:
    t = re.sub(r"\$?\d[\d,]*(?:\.\d+)?", _num, text)
    t = re.sub(r"[^\w\s']", " ", t).lower()
    return re.sub(r"\s+", " ", t).strip()


def misheard(text: str) -> bool:
    """True if speechify changed a number's value in this reply."""
    return speechify(text) != _spoken(text)


def speechify(text: str) -> str:
    t = _spoken(text)
    if int(hashlib.sha256(text.encode()).hexdigest(), 16) % 3 == 0:
        for teen, ty in TEEN_TY.items():
            if re.search(rf"\b{teen}\b", t):
                t = re.sub(rf"\b{teen}\b", ty, t, count=1)
                break
    return t
