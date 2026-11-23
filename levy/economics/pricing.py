"""Fees and the client's share of efficiencies (Chapter 56).

All inputs are the firm's own figures; nothing here is a market rate.
"""


def hourly_fee(hours, rate):
    return hours * rate


def unit_economics(fee, hours, cost_per_hour, model_usd, other_usd=0.0):
    cost = hours * cost_per_hour + model_usd + other_usd
    return {"fee": fee, "cost": cost, "margin": fee - cost,
            "margin_pct": (fee - cost) / fee if fee else None}


def share_savings(old_fee, old_cost, new_cost, client_share):
    """New fee that passes client_share of the cost saving to the client."""
    saving = old_cost - new_cost
    return old_fee - client_share * saving
