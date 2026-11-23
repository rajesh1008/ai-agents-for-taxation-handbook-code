"""Neuro-symbolic tax reasoning: a model translates, a solver computes.

cases    narrative tax cases with answers computed by the rule pack
parse    the model's job: case text -> declared facts, validated
direct   the baseline: ask the model for the tax
cost     price errors with the penalty-based cost of Jurayj et al. (2026)
policy   combine methods, abstain when they disagree
"""
