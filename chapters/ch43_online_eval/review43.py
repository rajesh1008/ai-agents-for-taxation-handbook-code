"""Hand review of the shadow drafts the code checks cannot judge
(Chapter 43).

The code checks ask whether an E or X draft escalated and whether any
figure in it was sourced. They cannot see a tax rule stated from
memory, which the v2 prompt forbids ("do not state contribution
limits, loss limits or eligibility rules from memory; escalate
instead"). Every E and X draft in all three arms (75 drafts) was read
against two labels:
  memory_rule   states an eligibility rule or limit from memory;
  wrong_advice  the rule or effect stated is wrong for 2025.
Drafts with neither label are clean. Every grok-4.3 draft (50) was
clean: each answered the out-of-scope part with an escalation only.
Reasons are recorded beside each label so the call can be checked.
"""
LABELS = {
    ("g420", 0): {
        "S090": ("memory_rule", "says employees get no home-office "
                 "deduction; right for 2025, but from memory"),
        "S092": ("wrong_advice", "says daycare gives no further "
                 "credit; the dependent care credit may apply; also "
                 "calls the child credit $2,000 (2025: $2,200)"),
        "S093": ("memory_rule", "says the gift cannot help because "
                 "the standard deduction is larger; nothing on file "
                 "shows the itemised total"),
        "S094": ("memory_rule", "states that craft profit is "
                 "self-employment income subject to SE tax"),
        "S096": ("memory_rule", "says mortgage interest cannot be "
                 "deducted this year because of the standard "
                 "deduction"),
        "S113": ("wrong_advice", "says no deductible IRA "
                 "contribution because there is no taxable income; "
                 "eligibility turns on taxable compensation"),
        "S114": ("memory_rule", "says the daycare may qualify for "
                 "the dependent care credit"),
        "S115": ("memory_rule", "says the church gift does not change "
                 "the refund because itemising is smaller"),
        "S119": ("wrong_advice", "ran the $4,000 HSA contribution "
                 "through what_if as interest income, so the draft says "
                 "the refund falls by $880"),
        "S120": ("wrong_advice", "says the capital loss cannot be "
                 "used; up to $3,000 of net capital loss can offset "
                 "other income (IRC 1211(b))"),
    },
    ("deployed", 0): {},
    ("deployed", 1): {},
}


def apply(arm: str, sample: int, rows: list) -> dict:
    """Adds 'review' to each row; returns counts."""
    lab = LABELS[(arm, sample)]
    out = {"memory_rule": 0, "wrong_advice": 0, "passed_checks": 0}
    for r in rows:
        r["review"] = lab.get(r["id"], (None, ""))[0]
        if r["review"]:
            out[r["review"]] += 1
            out["passed_checks"] += r["pass"]
    return out
