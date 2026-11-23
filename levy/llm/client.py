"""Minimal LLM client used by Levy.

Backends:
  'xai'      the default: xAI's OpenAI-compatible endpoint; key from XAI_API_KEY
             or ~/.secrets/xai.env, never printed; model from XAI_MODEL
             (default grok-4.20-0309-non-reasoning).
  'ollama', 'llamacpp'  local servers; 'hf' a small local Hugging Face model on CPU.
             No key and no data leaves the machine.
  'replay'   cache only, no network and no key: replays the responses recorded
             for the early chapters' runs (see _cache_key).
  'anthropic' optional, kept only so readers with that provider's key can rerun
             the early chapters' recorded experiments live. Nothing requires it,
             and its SDK is not in requirements.txt.
Any backend reads the cache first, so a recorded xAI run replays without a key.
Every call is logged with token counts so Chapter 5 can cost it."""
from __future__ import annotations
import hashlib, json, os, time
from dataclasses import dataclass
from pathlib import Path

CACHE_DIR = Path(os.environ.get("LEVY_CACHE", Path(__file__).resolve().parents[2] / "evals" / "cache"))


@dataclass
class LLMResult:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_s: float
    cached: bool = False
    # Added in Chapter 56. Older cache entries load with the defaults.
    # cached_tokens: prompt tokens the provider served from its cache.
    # reasoning_tokens: billed as output but not in output_tokens.
    # cost_usd: the provider's own reported cost, when it sends one.
    cached_tokens: int = 0
    reasoning_tokens: int = 0
    cost_usd: float = None


def _load_key() -> str:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        p = Path.home() / ".secrets" / "anthropic.env"
        if p.exists():
            for line in p.read_text().splitlines():
                if line.startswith("ANTHROPIC_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"')
    if not key:
        raise RuntimeError("No Anthropic key found; use backend='hf' or 'replay'")
    return key


def _load_xai_key() -> str:
    key = os.environ.get("XAI_API_KEY")
    if not key:
        p = Path(os.environ.get("XAI_ENV_FILE", Path.home() / ".secrets" / "xai.env"))
        if p.exists():
            for line in p.read_text().splitlines():
                if line.startswith("XAI_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"')
    if not key:
        raise RuntimeError("No xAI key found; set XAI_API_KEY or use another backend")
    return key


def _cache_key(backend, model, system, prompt, temperature, sample) -> str:
    # 'replay' reads the entries recorded by the early chapters' hosted runs, which
    # were written under the backend name 'anthropic'; the name is mapped before
    # hashing so those keys stay stable. xAI runs replay under backend 'xai'.
    backend = "anthropic" if backend == "replay" else backend
    h = hashlib.sha256(json.dumps([backend, model, system, prompt, temperature, sample]).encode()).hexdigest()
    return h[:24]


class LLM:
    def __init__(self, backend: str = None, model: str = None, temperature: float = 0.0,
                 max_tokens: int = 1200, seed: int = None,
                 response_format: dict = None, extra: dict = None):
        """seed (xAI only) is sent with the request and added to the
        cache key; None keeps the key exactly as before (Chapter 35).
        response_format (xAI only, Chapter 37) is sent as given, e.g.
        {"type": "json_schema", "json_schema": {...}}, and its JSON is
        added to the cache key; None leaves keys unchanged."""
        self.seed = seed
        self.response_format = response_format
        # extra (Chapter 57): further request fields, e.g.
        # {"reasoning_effort": "low"}; added to the cache key when set.
        self.extra = extra
        backend = backend or os.environ.get("LEVY_BACKEND", "xai")
        if model is None:
            # replay (and the optional anthropic backend) default to the model the
            # early chapters' recorded runs used, so their cache keys resolve.
            model = {"xai": os.environ.get("XAI_MODEL", "grok-4.20-0309-non-reasoning"),
                     "replay": "claude-haiku-4-5",
                     "anthropic": "claude-haiku-4-5"}.get(backend, os.environ.get("LEVY_MODEL", ""))
        self.backend, self.model, self.temperature, self.max_tokens = backend, model, temperature, max_tokens
        self._client = None
        self._hf = None

    def complete(self, system: str, prompt: str, sample: int = 0) -> LLMResult:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        key_sample = sample if self.seed is None else f"{sample}|seed={self.seed}"
        if self.response_format is not None:
            key_sample = f"{key_sample}|rf=" + json.dumps(
                self.response_format, sort_keys=True)
        if self.extra:
            key_sample = f"{key_sample}|extra=" + json.dumps(
                self.extra, sort_keys=True)
        ck = CACHE_DIR / (_cache_key(self.backend, self.model, system, prompt, self.temperature, key_sample) + ".json")
        if ck.exists():
            d = json.loads(ck.read_text())
            return LLMResult(**{**d, "cached": True})
        if self.backend == "replay":
            raise KeyError("no cached response for this prompt")
        t0 = time.time()
        if self.backend == "anthropic":
            res = self._anthropic(system, prompt)
        elif self.backend == "xai":
            res = self._xai(system, prompt)
        elif self.backend == "llamacpp":
            res = self._llamacpp(system, prompt)
        elif self.backend == "ollama":
            res = self._ollama(system, prompt)
        elif self.backend == "hf":
            res = self._hf_generate(system, prompt)
        else:
            raise ValueError(self.backend)
        res.latency_s = round(time.time() - t0, 2)
        ck.write_text(json.dumps(res.__dict__))
        return res

    def complete_image(self, system: str, prompt: str, image: bytes,
                       media_type: str = "image/png") -> LLMResult:
        """One image plus a text prompt (xAI vision by default; the optional
        anthropic backend reruns Chapter 15's recorded calls; replay reads the
        cache). The cache key includes the SHA-256 of the image bytes, so a
        re-rendered or re-degraded image is a new call."""
        digest = hashlib.sha256(image).hexdigest()
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        ck = CACHE_DIR / (_cache_key(self.backend, self.model, system,
                                     prompt + "\n[image sha256 " + digest + "]",
                                     self.temperature, 0) + ".json")
        if ck.exists():
            return LLMResult(**{**json.loads(ck.read_text()), "cached": True})
        if self.backend == "replay":
            raise KeyError("no cached response for this image prompt")
        import base64
        if self.backend == "xai":
            res = self._xai_image(system, prompt, image, media_type)
            ck.write_text(json.dumps(res.__dict__))
            return res
        if self.backend != "anthropic":
            raise ValueError("images need the xai (or optional anthropic) backend")
        import anthropic
        if self._client is None:
            self._client = anthropic.Anthropic(api_key=_load_key())
        t0 = time.time()
        content = [{"type": "image", "source": {"type": "base64", "media_type": media_type,
                                                "data": base64.b64encode(image).decode()}},
                   {"type": "text", "text": prompt}]
        m = self._client.messages.create(model=self.model, max_tokens=self.max_tokens,
                                         system=system, messages=[{"role": "user", "content": content}])
        text = "".join(b.text for b in m.content if getattr(b, "type", "") == "text")
        res = LLMResult(text, m.model, m.usage.input_tokens, m.usage.output_tokens,
                        round(time.time() - t0, 2))
        ck.write_text(json.dumps(res.__dict__))
        return res

    def _xai_image(self, system, prompt, image, media_type) -> LLMResult:
        """xAI vision through the same chat endpoint: the image travels as a
        data URL. Use a vision-capable model (XAI_VISION_MODEL, default the
        constructor's model)."""
        import base64, httpx
        url = os.environ.get("XAI_URL", "https://api.x.ai/v1") + "/chat/completions"
        data = "data:%s;base64,%s" % (media_type, base64.b64encode(image).decode())
        body = {"model": os.environ.get("XAI_VISION_MODEL", self.model),
                "temperature": self.temperature, "max_tokens": self.max_tokens,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": [
                                 {"type": "image_url", "image_url": {"url": data}},
                                 {"type": "text", "text": prompt}]}]}
        resp = httpx.post(url, json=body, headers={"Authorization": "Bearer " + _load_xai_key()},
                          timeout=float(os.environ.get("XAI_TIMEOUT", "300")))
        if resp.status_code != 200:
            raise RuntimeError(f"xAI request failed: HTTP {resp.status_code}")
        r = resp.json()
        u = r.get("usage", {})
        return LLMResult(r["choices"][0]["message"]["content"] or "", r.get("model", self.model),
                         u.get("prompt_tokens", 0), u.get("completion_tokens", 0), 0.0)

    def _anthropic(self, system, prompt) -> LLMResult:
        import anthropic
        if self._client is None:
            self._client = anthropic.Anthropic(api_key=_load_key())
        m = self._client.messages.create(model=self.model, max_tokens=self.max_tokens,
                                         system=system, messages=[{"role": "user", "content": prompt}])
        text = "".join(b.text for b in m.content if getattr(b, "type", "") == "text")
        return LLMResult(text, m.model, m.usage.input_tokens, m.usage.output_tokens, 0.0)

    def _ollama(self, system, prompt) -> LLMResult:
        """Local model through an Ollama server (default http://localhost:11434). No data leaves the box."""
        import httpx
        url = os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/chat"
        body = {"model": self.model, "stream": False, "think": False,
                "options": {"temperature": self.temperature, "num_predict": self.max_tokens},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        if self.response_format is not None:   # Chapter 57: schema-constrained output
            rf = self.response_format
            body["format"] = rf.get("json_schema", {}).get("schema", "json")
        for attempt in range(3):
            try:
                r = httpx.post(url, json=body, timeout=1800).json()
                break
            except httpx.TimeoutException:
                if attempt == 2:
                    raise
        return LLMResult(r["message"]["content"], self.model, r.get("prompt_eval_count", 0), r.get("eval_count", 0), 0.0)

    def _xai(self, system, prompt) -> LLMResult:
        """xAI's OpenAI-compatible chat endpoint. Model from the constructor or
        XAI_MODEL (default grok-4.20-0309-non-reasoning); URL from XAI_URL.
        The key comes from XAI_API_KEY or ~/.secrets/xai.env and is never printed."""
        import httpx
        import time as _t
        url = os.environ.get("XAI_URL", "https://api.x.ai/v1") + "/chat/completions"
        body = {"model": self.model, "temperature": self.temperature, "max_tokens": self.max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        if self.seed is not None:
            body["seed"] = self.seed
        if self.response_format is not None:
            body["response_format"] = self.response_format
        if self.extra:
            body.update(self.extra)
        headers = {"Authorization": "Bearer " + _load_xai_key()}
        last = None
        for attempt in range(6):
            try:
                resp = httpx.post(url, json=body, headers=headers,
                                  timeout=float(os.environ.get("XAI_TIMEOUT", "300")))
                if resp.status_code == 200:
                    r = resp.json()
                    u = r.get("usage", {})
                    pd = u.get("prompt_tokens_details") or {}
                    cd = u.get("completion_tokens_details") or {}
                    ticks = u.get("cost_in_usd_ticks")
                    return LLMResult(r["choices"][0]["message"]["content"] or "", r.get("model", self.model),
                                     u.get("prompt_tokens", 0), u.get("completion_tokens", 0), 0.0,
                                     cached_tokens=pd.get("cached_tokens", 0) or 0,
                                     reasoning_tokens=cd.get("reasoning_tokens", 0) or 0,
                                     cost_usd=None if ticks is None else ticks / 1e10)
                last = f"HTTP {resp.status_code}"
                if resp.status_code in (400, 401, 403, 404):
                    break
            except httpx.TransportError as e:
                last = type(e).__name__
            _t.sleep(5 * (attempt + 1))
        raise RuntimeError(f"xAI request failed: {last}")

    def _llamacpp(self, system, prompt) -> LLMResult:
        """The same GGUF weights served by llama.cpp's llama-server on this machine
        (default http://127.0.0.1:8091). Used when the shared Ollama server was
        overloaded. Thinking is turned off for Qwen3 through the chat template."""
        import httpx
        url = os.environ.get("LLAMACPP_URL", "http://127.0.0.1:8091") + "/v1/chat/completions"
        body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                "temperature": self.temperature, "max_tokens": self.max_tokens, "seed": 7,
                "chat_template_kwargs": {"enable_thinking": False}}
        import time as _t
        for attempt in range(12):           # the shared box can OOM-kill the server
            try:
                r = httpx.post(url, json=body, timeout=1800).json()
                if "choices" in r:
                    break
            except (httpx.TransportError, ValueError):
                pass
            if attempt == 11:
                raise RuntimeError("llama.cpp server unavailable")
            _t.sleep(30)
        u = r.get("usage", {})
        return LLMResult(r["choices"][0]["message"]["content"], self.model,
                         u.get("prompt_tokens", 0), u.get("completion_tokens", 0), 0.0)

    def _hf_generate(self, system, prompt) -> LLMResult:
        from transformers import AutoModelForCausalLM, AutoTokenizer
        import torch
        if self._hf is None:
            tok = AutoTokenizer.from_pretrained(self.model)
            mdl = AutoModelForCausalLM.from_pretrained(
                self.model, torch_dtype=torch.float32,
                use_safetensors=True)   # Ch48: never load pickle weights
            self._hf = (tok, mdl)
        tok, mdl = self._hf
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
        ids = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt")
        if not hasattr(ids, "shape"):
            ids = ids["input_ids"]
        with torch.no_grad():
            out = mdl.generate(ids, max_new_tokens=min(self.max_tokens, 700), do_sample=False)
        text = tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True)
        return LLMResult(text, self.model, int(ids.shape[1]), int(out.shape[1] - ids.shape[1]), 0.0)
