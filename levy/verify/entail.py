"""Does the source say that? Three judges (Chapter 36).

lexical   share of the claim's content words found in the source.
v1        the model answers yes or no to "does the source support it".
v2        the model picks supported / contradicted / not_addressed and
          must copy the words that decide it; "supported" counts only
          if those words are really in the source (quote_in).

The judges see one claim and one source text. A claim that cites two
sources is checked against each; see loop.py.
"""
import json
import re
from typing import Optional

from levy.research.verify import quote_in

STOP = set("""a an the of to in on for and or by is are be was were as at
that this it its with from not no any if than then which who whom must may
can will shall should under after before within such each all their his her
""".split())


def words(s: str):
    return [w for w in re.findall(r"[a-z0-9$.,%-]+", (s or "").lower())
            if w.strip(".,") and w.strip(".,") not in STOP]


def lexical(claim: str, source: str, threshold: float = 0.6) -> dict:
    cw = {w.strip(".,") for w in words(claim)}
    sw = {w.strip(".,") for w in words(source)}
    share = len(cw & sw) / max(1, len(cw))
    return {"verdict": "supported" if share >= threshold else
            "not_addressed", "share": round(share, 3)}


SYSTEM = ("You check citations in tax work papers. You are given one "
          "source text and one claim that cites it. Judge only from the "
          "source text.")

V1 = """Source text:
\"\"\"{source}\"\"\"

Claim: {claim}

Does the source text support the claim? Answer yes or no."""

V2 = """Source text:
\"\"\"{source}\"\"\"

Claim: {claim}

Decide one of:
- "supported": the source text states what the claim says.
- "contradicted": the source text states something incompatible.
- "not_addressed": the source text does not decide the claim.
Reply with JSON only: {{"verdict": "...", "quote": "the words copied
exactly from the source text that decide it, or empty"}}"""


def parse_v1(text: str) -> str:
    """First word, ignoring markdown: the model often writes **Yes**.
    The first version read only a bare leading "yes" and turned 22 of
    the model's 53 yes answers into rejections, 20 of them on pairs
    that were supported."""
    t = re.sub(r"^[\s*_#>`\"']+", "", (text or "").lower())
    return "supported" if re.match(r"yes\b", t) else "not_supported"


def parse_v2(text: str, source: str) -> dict:
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        d = {}
    v = str(d.get("verdict", "")).strip().lower()
    q = str(d.get("quote", "") or "")
    qok = quote_in(q, [source])
    if v not in ("supported", "contradicted", "not_addressed"):
        v = "unparsed"
    accepted = v == "supported" and qok
    return {"verdict": v, "quote_ok": qok, "accepted": accepted,
            "quote": q}


def judge(llm, claim: str, source: str, version: str = "v2",
          sample: int = 0) -> dict:
    tpl = V1 if version == "v1" else V2
    r = llm.complete(SYSTEM, tpl.format(source=source, claim=claim),
                     sample=sample)
    out = {"tokens": [r.input_tokens, r.output_tokens]}
    if version == "v1":
        out["verdict"] = parse_v1(r.text)
        out["accepted"] = out["verdict"] == "supported"
    else:
        out.update(parse_v2(r.text, source))
    return out
