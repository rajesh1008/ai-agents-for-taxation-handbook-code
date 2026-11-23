"""A single-agent tool loop over an OpenAI-compatible chat endpoint (xAI by
default). The model proposes tool calls, code runs them, results go back,
until the model answers or the step budget runs out.

The chat function is injectable, so tests run with a scripted fake and the
experiments run against the hosted model. Responses are cached on disk by the
hash of the request, so a rerun costs nothing."""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List

from levy.llm.client import CACHE_DIR, _load_xai_key


@dataclass
class LoopTool:
    name: str
    description: str
    parameters: dict
    fn: Callable[..., object]

    def spec(self):
        return {"type": "function", "function": {"name": self.name, "description": self.description,
                                                 "parameters": self.parameters}}


@dataclass
class LoopRun:
    answer: str = ""
    steps: int = 0
    calls: List[dict] = field(default_factory=list)
    input_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    stopped_by_budget: bool = False
    refused_tools: List[str] = field(default_factory=list)


def xai_chat(model=None, temperature=0.0, max_tokens=600, conv_id=None):
    model = model or os.environ.get("XAI_MODEL", "grok-4.20-0309-non-reasoning")

    def chat(messages, tools):
        import httpx
        import time
        body = {"model": model, "temperature": temperature, "max_tokens": max_tokens,
                "messages": messages, "tools": tools}
        key = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        ck = Path(CACHE_DIR) / f"loop_{key}.json"
        if ck.exists():
            return json.loads(ck.read_text())
        headers = {"Authorization": "Bearer " + _load_xai_key()}
        if conv_id:
            headers["x-grok-conv-id"] = conv_id
        url = os.environ.get("XAI_URL", "https://api.x.ai/v1") + "/chat/completions"
        last = None
        for attempt in range(6):
            try:
                r = httpx.post(url, json=body, headers=headers, timeout=300)
                if r.status_code == 200:
                    out = r.json()
                    ck.parent.mkdir(parents=True, exist_ok=True)
                    ck.write_text(json.dumps(out))
                    return out
                last = f"HTTP {r.status_code}"
                if r.status_code in (400, 401, 403, 404):
                    break
            except httpx.TransportError as e:
                last = type(e).__name__
            time.sleep(5 * (attempt + 1))
        raise RuntimeError(f"xAI request failed: {last}")
    return chat


def run_loop(system: str, user: str, tools: List[LoopTool], chat: Callable, max_steps: int = 6,
             max_calls: int | None = None) -> LoopRun:
    """max_steps counts model turns; max_calls counts tool calls, since one turn
    can request several. A call over max_calls is refused and the refusal is
    returned to the model as data."""
    by_name: Dict[str, LoopTool] = {t.name: t for t in tools}
    specs = [t.spec() for t in tools]
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    run = LoopRun()
    for step in range(1, max_steps + 1):
        r = chat(messages, specs)
        u = r.get("usage", {})
        run.steps = step
        run.input_tokens += u.get("prompt_tokens", 0)
        run.cached_tokens += (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
        run.output_tokens += u.get("completion_tokens", 0)
        msg = r["choices"][0]["message"]
        calls = msg.get("tool_calls") or []
        messages.append({k: v for k, v in msg.items() if k in ("role", "content", "tool_calls")})
        if not calls:
            run.answer = msg.get("content") or ""
            return run
        for c in calls:
            name = c["function"]["name"]
            try:
                args = json.loads(c["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            tool = by_name.get(name)
            if max_calls is not None and len(run.calls) >= max_calls:
                run.refused_tools.append(name)
                out = {"error": "tool-call budget reached; answer from what you have"}
            elif tool is None:
                run.refused_tools.append(name)
                out = {"error": f"no tool named {name}"}
            else:
                try:
                    out = tool.fn(**args)
                except Exception as e:  # tool errors go back as data
                    out = {"error": f"{type(e).__name__}: {e}"}
            run.calls.append({"tool": name, "args": args})
            messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": json.dumps(out, default=str)})
    run.stopped_by_budget = True
    return run
