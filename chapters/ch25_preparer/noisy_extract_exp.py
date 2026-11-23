"""Extraction under scan noise: does extract-then-engine survive bad scans?

Ashgrove-51's documents are rendered three ways and the model extracts
facts from each (same SYS_EXTRACT prompt as ashgrove51_exp):

  clean   the text documents exactly as in ashgrove51_exp
  scan    OCR-style noise: some digits read as letters (0->O, 1->l,
          5->S, 8->B), spaced thousands, header junk, box order shuffled
  hard    scan noise plus: some decimal points lost, box labels cut
          down to "Bx1", "Bx2"

The engine computes from the extracted facts. A provenance validator,
which never sees the truth, checks that every extracted amount appears
in the OCR-normalised document text and that qualified dividends do not
exceed ordinary dividends. Anything it flags goes to a person.

xAI grok-4.20-0309-non-reasoning, temperature 0, cached.
    python -m chapters.ch25_preparer.noisy_extract_exp
"""
import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

from levy.core.models import TaxpayerCase
from levy.evals.scoring import score_one
from levy.llm.client import LLM
from levy.prepare.extract_check import validate, normalise  # noqa: F401
from levy.rules.ty2025 import compute
from chapters.ch25_preparer.ashgrove51_exp import (DATA, SYS_EXTRACT,
                                                   documents)

HERE = Path(__file__).parent
OUT = HERE / "noisy_extract_results.json"
OCR = {"0": "O", "1": "l", "5": "S", "8": "B"}
AMT = re.compile(r"\d{1,3}(?:,\d{3})*\.\d{2}")


def _noisy_amount(s, rng, hard):
    s2 = s.replace(",", " ") if rng.random() < 0.5 else s
    if hard and rng.random() < 0.15:
        s2 = s2.replace(".", "")
    out = []
    for ch in s2:
        out.append(OCR[ch] if ch in OCR and rng.random() < 0.12 else ch)
    return "".join(out)


def render(c, level, seed):
    text = documents(c)
    if level == "clean":
        return text
    rng = random.Random(f"{c['case_id']}:{level}:{seed}")
    hard = level == "hard"
    lines = []
    for line in text.split("\n"):
        if line.startswith("Form W-2"):
            lines.append("Copy B To Be Filed With Employee's FEDERAL Tax "
                         "Return  OMB No. 1545-0008")
            head, _, rest = line.partition(": ")
            parts = rest.rstrip(".").split("; ")
            if rng.random() < 0.5:
                parts.reverse()          # box 2 printed before box 1
            line = head + ": " + "; ".join(parts) + "."
            if hard:
                line = (line.replace("box 1 wages, tips, other "
                                     "compensation", "Bx1")
                        .replace("box 2 federal income tax withheld",
                                 "Bx2"))
        line = AMT.sub(lambda m: _noisy_amount(m.group(), rng, hard), line)
        lines.append(line)
    return "\n".join(lines)


def extract(llm, doc, c):
    t = llm.complete(SYS_EXTRACT, "Documents:\n" + doc).text
    m = re.findall(r"```json\s*(\{.*?\})\s*```", t, re.S)
    data = json.loads(m[-1] if m else t[t.find("{"): t.rfind("}") + 1])
    data.update(case_id=c["case_id"], tax_year=2025)
    for k in ("w2s", "interest", "dividends", "dependents"):
        data.setdefault(k, [])
    return data


def _canon(x):
    """Compare amounts numerically ("96336" equals "96336.00")."""
    if isinstance(x, dict):
        return {k: _canon(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_canon(v) for v in x]
    if isinstance(x, str) and re.fullmatch(r"-?\d+(?:\.\d+)?", x):
        return Decimal(x).quantize(Decimal("0.01"))
    return x


def _diff(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted(set(a) | set(b))
                for d in _diff(a.get(k), b.get(k), f"{path}.{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b))
                for d in _diff(x, y, f"{path}[{i}]")]
    return [] if a == b else [[path, str(a), str(b)]]


def run_one(rec, level, llm):
    c, gold = rec["input"], rec["gold"]
    doc = render(c, level, 0)
    row = dict(case_id=c["case_id"], level=level)
    try:
        facts = extract(llm, doc, c)
        truth = _canon(TaxpayerCase.from_dict(c).to_dict())
        got = _canon(TaxpayerCase.from_dict(facts).to_dict())
        row["facts_ok"] = got == truth
        row["fact_diffs"] = _diff(truth, got)
        row["strict"] = not score_one(
            compute(TaxpayerCase.from_dict(facts)).as_fields(),
            gold)["wrong"]
        row["flags"] = validate(facts, doc)
    except Exception as e:
        row.update(facts_ok=False, strict=False,
                   flags=[f"extraction failed: {type(e).__name__}"])
    row["flagged"] = bool(row["flags"])
    return row


def summarise(rows):
    out = {}
    for level in ("clean", "scan", "hard"):
        rs = [r for r in rows if r["level"] == level]
        wrong = [r for r in rs if not r["facts_ok"]]
        out[level] = dict(
            returns=len(rs),
            facts_exact=sum(r["facts_ok"] for r in rs),
            strict_returns=sum(r["strict"] for r in rs),
            flagged=sum(r["flagged"] for r in rs),
            wrong_caught=sum(r["flagged"] for r in wrong),
            wrong_missed=sum(not r["flagged"] for r in wrong),
            false_alarms=sum(r["flagged"] for r in rs if r["facts_ok"]),
            unflagged_and_right=sum(1 for r in rs if r["facts_ok"]
                                    and not r["flagged"]))
    return out


def main():
    recs = [json.loads(p.read_text()) for p in sorted(DATA.glob("AG-*.json"))]
    llm = LLM(backend="xai", temperature=0.0, max_tokens=2000)
    jobs = [(r, lv) for lv in ("clean", "scan", "hard") for r in recs]
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(lambda j: run_one(j[0], j[1], llm), jobs))
    s = summarise(rows)
    OUT.write_text(json.dumps(dict(model=llm.model, summary=s, rows=rows),
                              indent=1))
    print(json.dumps(s, indent=1))
    return s


if __name__ == "__main__":
    main()
