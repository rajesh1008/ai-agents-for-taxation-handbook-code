"""Token counts. A rough count (characters / 4) is enough for budgeting;
a model's own tokenizer can be plugged in where exact numbers matter."""
from __future__ import annotations

from typing import Callable, Optional

_counter: Optional[Callable[[str], int]] = None


def set_counter(fn: Callable[[str], int]) -> None:
    global _counter
    _counter = fn


def count(text: str) -> int:
    if _counter is not None:
        return _counter(text)
    return max(1, (len(text) + 3) // 4)
