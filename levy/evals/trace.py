"""Traces for evaluation (Chapter 38).

A trace is the record of one task: every model call and every tool call,
in order, with inputs, outputs, tokens and timing. Span attributes use
the names of the OpenTelemetry semantic conventions for generative AI
where one exists (gen_ai.operation.name, gen_ai.request.model,
gen_ai.usage.input_tokens, gen_ai.usage.output_tokens,
gen_ai.tool.name), so the same records could be exported to any
OpenTelemetry back end. Levy stores them as JSON lines.
"""
import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Span:
    name: str
    attributes: Dict[str, Any]
    input: Any = None
    output: Any = None
    start: float = field(default_factory=time.time)
    end: Optional[float] = None
    error: Optional[str] = None


@dataclass
class Trace:
    task_id: str
    trace_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    spans: List[Span] = field(default_factory=list)
    final: Any = None
    labels: Dict[str, Any] = field(default_factory=dict)

    def model_call(self, model, messages, text, tool_calls, tin, tout):
        self.spans.append(Span("chat", {
            "gen_ai.operation.name": "chat",
            "gen_ai.request.model": model,
            "gen_ai.usage.input_tokens": tin,
            "gen_ai.usage.output_tokens": tout},
            input=len(messages), output={"text": text,
                                         "tool_calls": tool_calls}))

    def tool_call(self, name, args, out, error=None):
        self.spans.append(Span("execute_tool " + name, {
            "gen_ai.operation.name": "execute_tool",
            "gen_ai.tool.name": name}, input=args, output=out,
            error=error))

    def tools_used(self) -> List[str]:
        return [s.attributes["gen_ai.tool.name"] for s in self.spans
                if s.attributes.get("gen_ai.operation.name") ==
                "execute_tool"]

    def tokens(self):
        ins = sum(s.attributes.get("gen_ai.usage.input_tokens", 0)
                  for s in self.spans)
        outs = sum(s.attributes.get("gen_ai.usage.output_tokens", 0)
                   for s in self.spans)
        return ins, outs

    def to_json(self) -> str:
        return json.dumps(asdict(self), default=str)

    @staticmethod
    def from_dict(d: dict) -> "Trace":
        t = Trace(d["task_id"], d["trace_id"], [], d.get("final"),
                  d.get("labels", {}))
        t.spans = [Span(**s) for s in d["spans"]]
        return t
