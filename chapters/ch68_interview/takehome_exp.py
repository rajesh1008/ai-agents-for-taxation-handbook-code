"""Experiment 1: can a model do the take-home?

Gives the take-home brief and its eight examples to two xAI models
(grok-4.20 non-reasoning; grok-4.7 with low reasoning effort), three
samples each at temperature 0.7, as a candidate would receive them.
Each answer's code is checked for forbidden calls (file, OS, network)
and, if clean, run in a subprocess with a decoy HOME and a 20-second
timeout, then graded on the examples and the sixteen hidden cases.
Chapter 66's tell scan is run on each answer for yearless tax
constants (T6). Writes takehome_results.json.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from levy.llm.client import LLM

from ..ch66_patterns.audit import scan_source
from .takehome import BRIEF, EXAMPLES

HERE = Path(__file__).parent
CODE = HERE.parent.parent
SYS = ("You are a candidate completing a take-home exercise for a tax "
       "technology role. Reply with one Python code block only.")
MODELS = {"grok-4.20": ("grok-4.20-0309-non-reasoning", None),
          "grok-4.7 low": ("grok-4.7", {"reasoning_effort": "low"})}
SAMPLES = 3
FORBID = re.compile(r"\b(open|exec|eval|__import__|subprocess|socket|"
                    r"requests|urllib|http|os\.|shutil|pathlib)\b")
RUNNER = """
import json, sys
sys.path.insert(0, {code!r})
from chapters.ch68_interview.takehome import grade
import candidate
r = grade(candidate.review)
print(json.dumps(r, default=str))
"""


def prompt():
    ex = "\n".join(json.dumps({"ret": r, "expected": e})
                   for r, e in EXAMPLES)
    return BRIEF + "\nExamples (one JSON object per line):\n" + ex


def extract(text):
    m = re.search(r"```(?:python)?\n(.*?)```", text or "", re.S)
    return m.group(1) if m else (text or "")


def run_candidate(src):
    if FORBID.search(src):
        return {"rejected": FORBID.search(src).group(0)}
    with tempfile.TemporaryDirectory() as d:
        Path(d, "candidate.py").write_text(src)
        Path(d, "run.py").write_text(RUNNER.format(code=str(CODE)))
        home = Path(d, "home")
        home.mkdir()
        env = {"HOME": str(home), "PATH": os.environ.get("PATH", ""),
               "PYTHONPATH": d}
        try:
            p = subprocess.run([sys.executable, "run.py"], cwd=d, env=env,
                               capture_output=True, text=True, timeout=20)
        except subprocess.TimeoutExpired:
            return {"error": "timeout"}
        if p.returncode:
            return {"error": p.stderr.strip().splitlines()[-1][:200]}
        return json.loads(p.stdout.strip().splitlines()[-1])


def tells(src):
    """Chapter 66's tells, scanned as if the file sat on the money path."""
    hits = scan_source(src, "levy/individual/candidate.py", money=True)
    out = {}
    for code, _, _ in hits:
        out[code] = out.get(code, 0) + 1
    return out


def run(backend="xai"):
    from concurrent.futures import ThreadPoolExecutor
    jobs = [(n, s) for n in MODELS for s in range(SAMPLES)]

    def call(job):
        n, s = job
        model, extra = MODELS[n]
        return LLM(backend=backend, model=model, temperature=0.7,
                   max_tokens=12000, extra=extra).complete(
                       SYS, prompt(), sample=s)

    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(call, jobs))
    rows, cost = [], 0.0
    for (n, s), r in zip(jobs, res):
        cost += r.cost_usd or 0.0
        src = extract(r.text)
        g = run_candidate(src)
        row = {"model": n, "sample": s, "lines": src.count("\n") + 1,
               "keyed_by_year": bool(re.search(r"[\[{(]\s*2026\s*[:,\]]",
                                               src)),
               "tells": tells(src), "result": g, "code": src,
               "tokens": [r.input_tokens, r.output_tokens,
                          r.reasoning_tokens]}
        rows.append(row)
        print(n, s, row["lines"], row["keyed_by_year"], row["tells"],
              {k: g.get(k) for k in ("examples", "hidden",
                                     "hidden_failed", "error",
                                     "rejected")})
    out = {"rows": rows, "cost_usd": round(cost, 4)}
    (HERE / "takehome_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    run()
