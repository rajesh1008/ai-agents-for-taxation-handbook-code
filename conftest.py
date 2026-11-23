"""Tests never call a hosted model: unless the caller chose a backend,
LLM() without one replays the response cache (no key, no network)."""
import os

os.environ.setdefault("LEVY_BACKEND", "replay")
