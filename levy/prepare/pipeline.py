"""Prepare pipeline: facts -> readiness -> engine -> explain -> export.

Each stage returns a named result; the pipeline refuses to advance when a
gate fails (missing documents, unbalanced facts, unexplained lines).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Dict, List, Optional

from ..individual.facts import Household
from .engine2026 import compute, Return
from .explain import explain_return, Explanation
from .export_xml import to_levy_xml
from .state import indiana_it40, StateReturn


class Stage(str, Enum):
    FACTS = "facts"
    READY = "ready"
    ENGINE = "engine"
    EXPLAIN = "explain"
    STATE = "state"
    EXPORT = "export"


@dataclass
class GateFail(Exception):
    stage: Stage
    reason: str

    def __str__(self):
        return f"{self.stage.value}: {self.reason}"


@dataclass
class PipelineResult:
    household: Optional[Household] = None
    ready: bool = False
    missing: List[str] = field(default_factory=list)
    federal: Optional[Return] = None
    explanations: List[Explanation] = field(default_factory=list)
    state: Optional[StateReturn] = None
    xml: str = ""
    seal: str = ""          # levy.review.provenance seal of the lines
    notes: Dict[str, str] = field(default_factory=dict)


@dataclass
class Pipeline:
    """Assemble a TY2026 return from a household and optional state inputs."""
    expected_docs: List[str] = field(default_factory=list)
    received_docs: List[str] = field(default_factory=list)
    county: str = "Hamilton"
    state_withholding: object = None   # Decimal
    local_withholding: object = None
    explain_fn: Optional[Callable] = None   # optional model explainer

    def run(self, household: Household) -> PipelineResult:
        out = PipelineResult(household=household)
        # ---- readiness
        missing = [d for d in self.expected_docs if d not in self.received_docs]
        out.missing = missing
        out.ready = not missing
        if missing:
            raise GateFail(Stage.READY, "missing " + ", ".join(missing))
        # ---- engine
        out.federal = compute(household, year=2026)
        from ..review.provenance import seal, facts_digest
        out.seal = seal(dict(out.federal.lines), facts_digest(household))
        # ---- explain
        fn = self.explain_fn or explain_return
        out.explanations = fn(out.federal, household)
        bad = [e for e in out.explanations if e.issues]
        if bad:
            raise GateFail(Stage.EXPLAIN,
                           f"{len(bad)} line(s) failed number/citation check")
        # ---- state
        from ..core.money import D, ZERO
        sw = self.state_withholding if self.state_withholding is not None else ZERO
        lw = self.local_withholding if self.local_withholding is not None else ZERO
        out.state = indiana_it40(out.federal, household, self.county, sw, lw)
        # ---- export
        out.xml = to_levy_xml(out.federal, household, out.state)
        return out
