"""Scoreboard metrics used from Chapter 2 onward (same definitions as TaxCalcBench:
strict = every evaluated field exact; lenient = every field within +/- $5; line-level = share of fields)."""
from __future__ import annotations
from typing import Dict, List, Optional
from ..rules.ty2025 import Return1040

FIELDS = Return1040.FIELDS


def score_one(pred: Optional[Dict[str, int]], gold: Dict[str, int], tol: int = 5) -> dict:
    if pred is None:
        return {"strict": False, "lenient": False, "lines_exact": 0, "lines_lenient": 0, "n": len(FIELDS),
                "wrong": list(FIELDS)}
    exact = [f for f in FIELDS if pred.get(f) == gold[f]]
    near = [f for f in FIELDS if pred.get(f) is not None and abs(pred[f] - gold[f]) <= tol]
    return {"strict": len(exact) == len(FIELDS), "lenient": len(near) == len(FIELDS),
            "lines_exact": len(exact), "lines_lenient": len(near), "n": len(FIELDS),
            "wrong": [f for f in FIELDS if f not in exact]}


def aggregate(rows: List[dict]) -> dict:
    n = len(rows)
    lines = sum(r["n"] for r in rows)
    return {"returns": n,
            "strict_pct": round(100 * sum(r["strict"] for r in rows) / n, 1),
            "lenient_pct": round(100 * sum(r["lenient"] for r in rows) / n, 1),
            "line_pct": round(100 * sum(r["lines_exact"] for r in rows) / lines, 1),
            "line_lenient_pct": round(100 * sum(r["lines_lenient"] for r in rows) / lines, 1)}


def pass_hat_k(per_case_runs: Dict[str, List[bool]], k: int) -> float:
    """pass^k: share of cases where ALL of the first k runs are strictly correct (tau-bench style)."""
    ok = [all(runs[:k]) for runs in per_case_runs.values() if len(runs) >= k]
    return round(100 * sum(ok) / len(ok), 1) if ok else 0.0
