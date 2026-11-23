"""Choosing an architecture per workflow: a decision function the firm can read.

Inputs are properties of the workflow, not of the model: whether the steps are
known in advance, the worst effect, whether outputs can be checked by code,
the volume, and how much evidence the firm has that a looser design works.
"""
from __future__ import annotations

from dataclasses import dataclass

from levy.agents.autonomy import Effect


@dataclass(frozen=True)
class WorkflowProfile:
    name: str
    steps_known: bool          # the sequence is the same every time
    worst_effect: Effect
    checkable: bool            # code can verify the output
    open_ended: bool           # research-like: next step depends on findings
    evidence_runs: int = 0     # evaluated runs supporting a looser design
    parallel: bool = False     # breaks into independent subtasks


EVIDENCE_NEEDED = 200


def choose(p: WorkflowProfile) -> str:
    if p.worst_effect in {Effect.FILE, Effect.MONEY} or p.steps_known:
        return "state machine"
    if p.checkable and not p.open_ended:
        return "generator-verifier"
    if p.worst_effect not in {Effect.READ, Effect.DRAFT}:
        return "planner-executor with plan validation"
    if p.evidence_runs < EVIDENCE_NEEDED:
        return "planner-executor with plan validation"
    if p.parallel:
        return "supervisor with specialists"
    return "single-agent loop with read-only tools"
