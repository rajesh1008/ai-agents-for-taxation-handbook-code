"""Re-validating a model change against the incumbent (Chapter 57).

A candidate replaces the incumbent for a task only if, on the task's
gold set, it is non-inferior on accuracy (the lower bound of the paired
bootstrap difference is above -margin), it adds no silent errors, and
its cost and latency are within the limits set for the task.
"""
from levy.evals.stats import mcnemar, paired_bootstrap


def compare(inc, cand, margin=0.02, max_cost_ratio=2.0,
            max_p95_ratio=3.0, inc_cost=1.0, cand_cost=1.0,
            inc_p95=1.0, cand_p95=1.0, inc_silent=0, cand_silent=0):
    """inc, cand: dicts item -> [bool] for the same items."""
    b = paired_bootstrap(inc, cand)
    a = [all(inc[i]) for i in sorted(inc)]
    c = [all(cand[i]) for i in sorted(inc)]
    gates = {
        "non_inferior": b["lo"] > -margin,
        "no_new_silent": cand_silent <= inc_silent,
        "cost": cand_cost <= max_cost_ratio * inc_cost,
        "latency": cand_p95 <= max_p95_ratio * inc_p95,
    }
    return {"diff": b, "mcnemar": mcnemar(a, c), "gates": gates,
            "approve": all(gates.values())}
