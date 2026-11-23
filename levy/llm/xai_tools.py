"""A tool-calling loop over xAI's OpenAI-compatible chat endpoint
(Chapter 38). Every request is cached by its full message list, so a
rerun replays the same trajectory without network calls. The key comes
from XAI_API_KEY or ~/.secrets/xai.env and is never printed."""
import hashlib
import json
import os
from typing import Callable, Dict, List

from levy.evals.trace import Trace
from levy.llm.client import CACHE_DIR, _load_xai_key

MODEL = "grok-4.20-0309-non-reasoning"


def _post(body: dict) -> dict:
    key = hashlib.sha256(json.dumps(body, sort_keys=True).encode()
                         ).hexdigest()[:24]
    ck = CACHE_DIR / f"tools_{key}.json"
    if ck.exists():
        return json.loads(ck.read_text())
    if os.environ.get("LEVY_BACKEND") == "replay":
        raise KeyError("no cached response")
    import httpx
    import time
    url = os.environ.get("XAI_URL", "https://api.x.ai/v1")
    last = None
    for attempt in range(5):
        try:
            r = httpx.post(url + "/chat/completions", json=body,
                           headers={"Authorization": "Bearer " +
                                    _load_xai_key()}, timeout=300)
            if r.status_code == 200:
                d = r.json()
                ck.write_text(json.dumps(d))
                return d
            last = f"HTTP {r.status_code}"
            if r.status_code in (400, 401, 403, 404):
                break
        except httpx.TransportError as e:
            last = type(e).__name__
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"xAI request failed: {last}")


def run(system: str, user: str, tools: List[dict],
        fns: Dict[str, Callable], task_id: str, temperature=0.7,
        sample=0, max_steps=6, model=MODEL) -> Trace:
    """tools: OpenAI-style function specs. fns: name -> callable(**args).
    Tool errors go back to the model as data. 'sample' is sent as a
    message-free tag in the cache key only, so samples differ."""
    tr = Trace(task_id)
    msgs = [{"role": "system", "content": system},
            {"role": "user", "content": user}]
    for _ in range(max_steps):
        body = {"model": model, "temperature": temperature,
                "max_tokens": 900, "messages": msgs, "tools": tools,
                "user": f"levy-sample-{sample}"}
        d = _post(body)
        m = d["choices"][0]["message"]
        u = d.get("usage", {})
        calls = m.get("tool_calls") or []
        tr.model_call(d.get("model", model), msgs, m.get("content"),
                      [{"name": c["function"]["name"],
                        "arguments": c["function"]["arguments"]}
                       for c in calls], u.get("prompt_tokens", 0),
                      u.get("completion_tokens", 0))
        msgs.append({"role": "assistant",
                     "content": m.get("content") or "",
                     **({"tool_calls": calls} if calls else {})})
        if not calls:
            tr.final = m.get("content") or ""
            return tr
        for c in calls:
            name = c["function"]["name"]
            try:
                args = json.loads(c["function"]["arguments"] or "{}")
                out = fns[name](**args) if name in fns else {
                    "error": f"unknown tool {name}"}
                err = out.get("error") if isinstance(out, dict) else None
            except Exception as e:  # noqa: BLE001  errors are data
                args, out = c["function"]["arguments"], {
                    "error": f"{type(e).__name__}: {e}"}
                err = out["error"]
            tr.tool_call(name, args, out, err)
            msgs.append({"role": "tool", "tool_call_id": c["id"],
                         "content": json.dumps(out, default=str)})
    tr.final = None
    tr.labels["stopped_by_budget"] = True
    return tr
