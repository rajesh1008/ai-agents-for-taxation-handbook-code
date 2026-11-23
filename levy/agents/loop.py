"""The smallest honest agent loop (Chapter 4): model proposes a tool call, code executes it,
result goes back, repeat until the model answers or the step budget runs out.

The default backend is xAI's OpenAI-compatible endpoint, through the same loop as
levy.arch.loop (Chapter 21), with responses cached on disk. The 'anthropic' backend
is kept only so the Chapter 4 traces recorded with it can be rerun by readers who
have that provider's key; nothing in the book requires it."""
from __future__ import annotations
import json
import os
from dataclasses import dataclass, field
from typing import Callable, Dict, List


@dataclass
class Tool:
    name: str
    description: str
    schema: dict
    fn: Callable[..., object]


@dataclass
class LoopResult:
    answer: str
    steps: int
    tool_calls: List[dict] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    stopped_by_budget: bool = False


def run_loop(system: str, user: str, tools: List[Tool], model: str = None,
             max_steps: int = 6, max_tokens: int = 800, backend: str = None,
             chat: Callable = None) -> LoopResult:
    """backend: 'xai' (default, or LEVY_BACKEND) or 'anthropic' (optional).
    chat: an injectable chat function for tests (see levy.arch.loop)."""
    backend = backend or os.environ.get("LEVY_BACKEND", "xai")
    if backend == "anthropic":
        return _run_anthropic(system, user, tools, model or "claude-haiku-4-5",
                              max_steps, max_tokens)
    from ..arch.loop import LoopTool, run_loop as _run, xai_chat
    res = LoopResult("", 0)

    def wrap(t):
        def fn(**kw):
            out = t.fn(**kw)
            res.tool_calls.append({"tool": t.name, "input": kw, "output": out})
            return out
        return LoopTool(t.name, t.description, t.schema, fn)

    run = _run(system, user, [wrap(t) for t in tools],
               chat or xai_chat(model=model, max_tokens=max_tokens),
               max_steps=max_steps)
    res.answer, res.steps = run.answer, run.steps
    res.input_tokens, res.output_tokens = run.input_tokens, run.output_tokens
    res.stopped_by_budget = run.stopped_by_budget
    return res


def _run_anthropic(system, user, tools, model, max_steps, max_tokens) -> LoopResult:
    import anthropic                      # optional dependency
    from ..llm.client import _load_key
    client = anthropic.Anthropic(api_key=_load_key())
    by_name: Dict[str, Tool] = {t.name: t for t in tools}
    specs = [{"name": t.name, "description": t.description, "input_schema": t.schema} for t in tools]
    messages = [{"role": "user", "content": user}]
    res = LoopResult("", 0)
    for step in range(1, max_steps + 1):
        m = client.messages.create(model=model, max_tokens=max_tokens, system=system, tools=specs, messages=messages)
        res.steps, res.input_tokens, res.output_tokens = step, res.input_tokens + m.usage.input_tokens, res.output_tokens + m.usage.output_tokens
        messages.append({"role": "assistant", "content": [b.model_dump() for b in m.content]})
        calls = [b for b in m.content if b.type == "tool_use"]
        if not calls:
            res.answer = "".join(b.text for b in m.content if b.type == "text")
            return res
        results = []
        for c in calls:
            tool = by_name.get(c.name)
            try:
                out = tool.fn(**c.input) if tool else {"error": f"unknown tool {c.name}"}
            except Exception as e:  # tool errors go back to the model as data, never crash the loop
                out = {"error": f"{type(e).__name__}: {e}"}
            res.tool_calls.append({"tool": c.name, "input": c.input, "output": out})
            results.append({"type": "tool_result", "tool_use_id": c.id, "content": json.dumps(out, default=str)})
        messages.append({"role": "user", "content": results})
    res.stopped_by_budget = True
    return res
