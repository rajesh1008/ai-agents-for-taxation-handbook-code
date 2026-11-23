"""Determination records: enough to re-perform a determination years later.

An auditor asks: on 15 October 2026, why did invoice 88123 line 2 carry no Illinois tax?
The record answers with the inputs, the engine and table versions, the result, and the ids of
the evidence relied on (certificate, VIES consultation, rate lookup). Records are append-only
JSON lines; `reperform` re-runs the engine on the stored inputs and reports any difference.
"""
import hashlib
import json
from dataclasses import asdict, dataclass, field
from decimal import Decimal
from typing import Callable, Dict, List

TABLES_DATED = "2026-11-15"
ENGINE_VERSION = "levy.indirect 0.11"


def _default(o):
    if isinstance(o, Decimal):
        return str(o)
    if hasattr(o, "isoformat"):
        return o.isoformat()
    if hasattr(o, "__dataclass_fields__"):
        return asdict(o)
    raise TypeError(type(o))


@dataclass
class DeterminationRecord:
    invoice: str
    line: int
    inputs: Dict
    result: Dict
    evidence: List[str] = field(default_factory=list)
    engine: str = ENGINE_VERSION
    tables: str = TABLES_DATED

    def to_json(self) -> str:
        body = json.dumps(asdict(self), default=_default, sort_keys=True)
        digest = hashlib.sha256(body.encode()).hexdigest()[:16]
        return json.dumps({"record": json.loads(body), "sha256_16": digest}, sort_keys=True)


def reperform(record_json: str, engine: Callable[[Dict], Dict]) -> List[str]:
    """Re-run `engine` on the stored inputs; return differences (empty list = re-performed)."""
    rec = json.loads(record_json)["record"]
    now = json.loads(json.dumps(engine(rec["inputs"]), default=_default))
    return [f"{k}: stored {rec['result'].get(k)!r}, now {now.get(k)!r}"
            for k in sorted(set(rec["result"]) | set(now)) if rec["result"].get(k) != now.get(k)]
