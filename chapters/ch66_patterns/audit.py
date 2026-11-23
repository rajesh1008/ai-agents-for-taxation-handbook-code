"""Experiment 1: look for six anti-pattern tells in Levy's own code.

A tell is a line of code that often, though not always, means an
anti-pattern is present. The scan is mechanical (Python's ast module);
each hit is then read by a person and recorded in REVIEW as a true
hit (the anti-pattern is there), a benign hit (the tell is there for a
good reason) or fixed (corrected this chapter). Writes audit_results.json.

  T1 float()   float conversion in a module on the money path
  T2 round()   built-in round in a module on the money path
  T3 clock     date.today(), datetime.now(), time.time() in levy/
  T4 swallow   bare except, or except Exception whose body is only pass
  T5 implicit  LLM(...) with no explicit model= argument
  T6 constant  a 2025-2027 tax parameter written as a literal outside
               the rules packs
"""
from __future__ import annotations

import ast
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
CODE = HERE.parent.parent
MONEY = {"individual", "rules", "payroll", "indirect", "corporate",
         "entities", "ledger", "close", "prepare", "arith", "money",
         "household", "planning", "arap", "core", "calendar",
         "controversy"}
PARAMS = {15750, 31500, 23625, 16100, 32200, 24150, 176100, 184500,
          192300, 40000, 40400, 197300, 394600, 201750, 403500,
          2500000, 2560000, 2640000, 4000000, 4090000}
PACK_DIRS = ("levy/rules/packs", "levy/rules/ty2025.py")


def _area(path):
    parts = path.relative_to(CODE).parts
    return parts[1] if parts[0] == "levy" and len(parts) > 2 else ""


def scan_file(path):
    return scan_source(path.read_text(), str(path.relative_to(CODE)),
                       _area(path) in MONEY)


def scan_source(src, rel, money):
    """Tells in one file's source; rel is its path under code/."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else (
                f.attr if isinstance(f, ast.Attribute) else "")
            base = (f.value.id if isinstance(f, ast.Attribute)
                    and isinstance(f.value, ast.Name) else "")
            if rel.startswith("levy/") and money and name == "float":
                out.append(("T1", rel, n.lineno))
            if rel.startswith("levy/") and money and name == "round" \
                    and isinstance(f, ast.Name):
                out.append(("T2", rel, n.lineno))
            if rel.startswith("levy/") and (
                    (base == "date" and name == "today") or
                    (base == "datetime" and name in ("now", "utcnow")) or
                    (base == "time" and name == "time")):
                out.append(("T3", rel, n.lineno))
            if name == "LLM" and not any(k.arg == "model"
                                         for k in n.keywords):
                out.append(("T5", rel, n.lineno))
        if isinstance(n, ast.ExceptHandler):
            bare = n.type is None
            broad = isinstance(n.type, ast.Name) and n.type.id in (
                "Exception", "BaseException")
            only_pass = all(isinstance(b, ast.Pass) for b in n.body)
            if bare or (broad and only_pass):
                out.append(("T4", rel, n.lineno))
        if isinstance(n, ast.Constant) and type(n.value) is int \
                and n.value in PARAMS and rel.startswith("levy/") \
                and money and not rel.startswith(PACK_DIRS):
            out.append(("T6", rel, n.lineno))
    return out


def scan(roots=("levy", "chapters")):
    hits = []
    for r in roots:
        for p in sorted((CODE / r).rglob("*.py")):
            if "__pycache__" in p.parts or p.parent.name == "ch66_patterns":
                continue
            hits += scan_file(p)
    return hits


# Hits corrected while writing the chapter (they no longer scan).
FIXED = [("T1", "levy/controversy/triage.py", 50,
          "CP14 amount parsed with float; now Decimal"),
         ("T4", "levy/prepare/extract_check.py", 47,
          "swallowed an unreadable W-2 amount; benign in effect, since "
          "the first loop already routes it, and changed anyway"),
         ("T4", "levy/prepare/extract_check.py", 54,
          "swallowed an unreadable dividend amount; benign in effect "
          "for the same reason, and changed anyway")]

# The four yearless constants Chapter 66 found (85 true hits included
# them), moved into rules packs keyed by year in the book's final
# revision. They no longer scan; they count here so the total stays 117.
FIXED += [("T6", "levy/individual/return1040.py", 34,
           "2025 SALT cap moved to levy/rules/ty2025.py as SALT_2025"),
          ("T6", "levy/payroll/us.py", 42,
           "2026 Pub 15-T checkbox table moved to levy/rules/packs/us_payroll.py"),
          ("T6", "levy/payroll/us.py", 42,
           "second literal in the same row, moved with the table"),
          ("T6", "levy/payroll/us.py", 55,
           "2026 wage base moved to levy/rules/packs/us_payroll.py")]

# Hits from code added after the chapter, each read by a person. The
# recorded total is 117 plus these.
ADDED_AFTER = [("T5", "chapters/ch04_llm_agent_basics/thinking_lab.py",
                "xAI path added when the default backend became xAI; "
                "covered by the T5 reading below")]

# The person's reading of each remaining hit: (tell, path prefix or
# "path:line") -> (verdict, reason). First match wins.
REVIEW = [
    ("T2", "levy/household/explain.py",
     "benign", "readability grade, not money"),
    ("T3", "levy/",
     "benign", "timestamp or latency recorded; no rule reads the clock"),
    ("T4", "chapters/ch22_tools_mcp_a2a/",
     "benign", "scoring code; an unparseable answer stays marked wrong"),
    ("T4", "chapters/ch37_schema_gates/lab37.py",
     "benign", "the fail-open gate Lab 37 builds on purpose"),
    ("T5", "chapters/",
     "true", "model chosen by an environment variable and a library "
             "default; not fixed, because the archived experiments' "
             "cache keys depend on it"),
    ("T6", "levy/rules/testing.py", "benign", "random test range"),
    ("T6", "levy/entities/", "benign", "keyed by tax year"),
    ("T6", "levy/payroll/filings.py", "benign", "keyed by tax year"),
    ("T6", "levy/prepare/engine2026.py", "benign",
     "module is the 2026 engine"),
    ("T6", "levy/individual/return1040.py", "true",
     "2025 SALT cap with no year attached"),
    ("T6", "levy/payroll/us.py", "true",
     "2026 table and wage base with no year attached"),
]


def verdict(h):
    tell, path, line = h
    for t, pre, v, why in REVIEW:
        if t == tell and path.startswith(pre):
            return v, why
    return "unreviewed", ""


def main():
    hits = scan()
    rows = [dict(tell=t, path=p, line=n, verdict=verdict((t, p, n))[0],
                 why=verdict((t, p, n))[1]) for t, p, n in hits]
    rows += [dict(tell=t, path=p, line=n, verdict="fixed", why=w)
             for t, p, n, w in FIXED]
    table = {}
    for r in rows:
        table.setdefault(r["tell"], Counter())[r["verdict"]] += 1
    summary = {t: dict(c) for t, c in sorted(table.items())}
    tot = Counter(r["verdict"] for r in rows)
    print(json.dumps(summary), dict(tot), len(rows))
    (HERE / "audit_results.json").write_text(json.dumps(
        {"summary": summary, "totals": dict(tot), "rows": rows},
        indent=1))
    return summary, tot


if __name__ == "__main__":
    main()
