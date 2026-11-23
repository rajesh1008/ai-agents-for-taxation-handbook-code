"""Mocks for testing tools against external services without touching them:
a transcript service with a rate limit, and a retrying caller that honours
Retry-After, retries only retryable statuses and stops at a budget."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Tuple


@dataclass
class MockTranscriptService:
    per_window: int = 3
    calls: int = 0
    window_calls: int = 0
    log: List[Tuple[int, str]] = field(default_factory=list)

    def get(self, client_id: str, authorised: bool) -> Tuple[int, Dict]:
        self.calls += 1
        if not authorised:
            self.log.append((403, client_id))
            return 403, {"error": "no authorisation on file"}
        if self.window_calls >= self.per_window:
            self.log.append((429, client_id))
            return 429, {"retry_after": 2}
        self.window_calls += 1
        self.log.append((200, client_id))
        return 200, {"client_id": client_id, "account_balance": "0.00", "synthetic": True}

    def new_window(self):
        self.window_calls = 0


RETRYABLE = {429, 500, 502, 503, 504}


def call_with_retry(fn: Callable[[], Tuple[int, Dict]], sleep: Callable[[float], None],
                    max_attempts: int = 4, max_wait: float = 30.0) -> Tuple[int, Dict, int]:
    waited, attempt = 0.0, 0
    while True:
        attempt += 1
        status, body = fn()
        if status < 400 or status not in RETRYABLE or attempt >= max_attempts:
            return status, body, attempt
        wait = float(body.get("retry_after", 2 ** attempt))
        if waited + wait > max_wait:
            return status, body, attempt
        sleep(wait)
        waited += wait
