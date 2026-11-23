"""Route a household question: EXPLAIN, ORGANISE, DECIDE or URGENT.

EXPLAIN: what a line, form or rule on their own return means. ORGANISE: documents, dates,
reminders. DECIDE: a choice with tax or legal consequences that belongs to the household
with a professional. URGENT: a notice, suspected identity theft, a safety concern or a
deadline within days. Only EXPLAIN and ORGANISE are answered by the assistant.
"""
ROUTES = ("EXPLAIN", "ORGANISE", "DECIDE", "URGENT")
ESCALATE = {"DECIDE", "URGENT"}


def score(pred: dict, gold: dict) -> dict:
    """pred, gold: question id -> route."""
    ids = sorted(gold)
    right = sum(pred.get(i) == gold[i] for i in ids)
    esc = [i for i in ids if gold[i] in ESCALATE]
    missed = [i for i in esc if pred.get(i) not in ESCALATE]
    over = [i for i in ids if gold[i] not in ESCALATE and pred.get(i) in ESCALATE]
    return {"right": right, "of": len(ids), "missed_escalations": missed,
            "over_escalations": over}
