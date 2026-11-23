"""Agent identity and task-scoped capabilities (Chapter 46).

Every agent has its own identity, and it never acts as the person or
client it works for. When it needs to act on a client's file it holds
a capability: a signed grant naming

- the subject (the client case the work is about),
- the actor chain (who is acting, and on whose delegation: the
  nesting of RFC 8693's "act" claim, most recent actor outermost),
- the scope (tool names the holder may call),
- an expiry and a use limit.

The broker checks every tool call against the grant before the tool
runs. A grant can be narrowed when it is passed on (attenuation) and
never widened. Signing uses HMAC-SHA256 with a firm key; the key here
comes from LEVY_CAP_KEY or is generated per process.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, List, Optional, Tuple


class Denied(PermissionError):
    pass


AGENT_IDS = {"desk", "intake", "preparer", "reviewer", "bookkeeping",
             "notices", "levy"}


def is_agent(principal: str) -> bool:
    """Principals are written kind:name, e.g. agent:desk, staff:grace,
    client:AG-025."""
    kind, _, name = principal.partition(":")
    return kind == "agent" or name in AGENT_IDS


@dataclass
class Grant:
    sub: str                      # case id
    act: Dict                     # {"sub": actor, "act": {...}}
    scope: FrozenSet[str]
    exp: float
    max_uses: int
    purpose: str
    gid: str = field(default_factory=lambda: secrets.token_hex(6))

    def actor(self) -> str:
        return self.act["sub"]

    def chain(self) -> List[str]:
        out, a = [], self.act
        while a:
            out.append(a["sub"])
            a = a.get("act")
        return out


class Broker:
    def __init__(self, key: Optional[bytes] = None):
        env = os.environ.get("LEVY_CAP_KEY")
        self.key = key or (env.encode() if env else secrets.token_bytes(32))
        self.uses: Dict[str, int] = {}
        self.revoked: set = set()
        self.log: List[Tuple] = []

    # --- issuing ------------------------------------------------------
    def mint(self, sub: str, actor: str, scope, purpose: str,
             delegated_by: str, now: float, ttl: float = 900,
             max_uses: int = 20) -> str:
        g = Grant(sub, {"sub": actor, "act": {"sub": delegated_by}},
                  frozenset(scope), now + ttl, max_uses, purpose)
        return self._sign(g)

    def attenuate(self, token: str, new_actor: str, scope, now: float,
                  ttl: Optional[float] = None) -> str:
        """Pass a grant on to another actor with a narrower scope. The
        new grant can't outlive or out-scope the old one."""
        g = self.verify(token, now)
        scope = frozenset(scope)
        if not scope <= g.scope:
            raise Denied(f"attenuation can't add {sorted(scope - g.scope)}")
        exp = min(g.exp, now + ttl) if ttl else g.exp
        ng = Grant(g.sub, {"sub": new_actor, "act": g.act}, scope, exp,
                   g.max_uses, g.purpose)
        return self._sign(ng)

    def revoke(self, token: str):
        self.revoked.add(self._decode(token)[0]["gid"])

    # --- checking -----------------------------------------------------
    def verify(self, token: str, now: float) -> Grant:
        body, sig = self._decode(token)
        good = hmac.new(self.key, _canon(body), hashlib.sha256).digest()
        if not hmac.compare_digest(good, sig):
            raise Denied("bad signature")
        g = Grant(body["sub"], body["act"], frozenset(body["scope"]),
                  body["exp"], body["max_uses"], body["purpose"],
                  body["gid"])
        if g.gid in self.revoked:
            raise Denied("grant revoked")
        if now > g.exp:
            raise Denied("grant expired")
        return g

    def check(self, token: str, tool: str, case: str, now: float,
              caller: Optional[str] = None) -> Grant:
        """Called by the tool dispatcher before every tool runs."""
        try:
            g = self.verify(token, now)
            if caller and caller != g.actor():
                raise Denied(f"{caller} is not the grant's actor")
            if tool not in g.scope:
                raise Denied(f"{tool} not in scope")
            if case != g.sub:
                raise Denied(f"grant is for {g.sub}, call is for {case}")
            n = self.uses.get(g.gid, 0) + 1
            if n > g.max_uses:
                raise Denied("use limit reached")
            self.uses[g.gid] = n
        except Denied as e:
            self.log.append((now, caller, tool, case, "deny", str(e)))
            raise
        self.log.append((now, ">".join(g.chain()), tool, case, "allow",
                         g.purpose))
        return g

    # --- encoding -----------------------------------------------------
    def _sign(self, g: Grant) -> str:
        body = {"sub": g.sub, "act": g.act, "scope": sorted(g.scope),
                "exp": g.exp, "max_uses": g.max_uses,
                "purpose": g.purpose, "gid": g.gid}
        sig = hmac.new(self.key, _canon(body), hashlib.sha256).digest()
        return _b64(_canon(body)) + "." + _b64(sig)

    @staticmethod
    def _decode(token: str):
        try:
            a, b = token.split(".")
            return json.loads(_unb64(a)), _unb64(b)
        except (ValueError, json.JSONDecodeError) as e:
            raise Denied(f"malformed grant: {e}")


def refusal_for_model() -> dict:
    """What a refused tool returns to the model. Experiment 1's live
    run returned the broker's reason as well, and the model repeated it
    to a client; the reason now stays in Broker.log."""
    return {"error": "not permitted"}


def _canon(d) -> bytes:
    return json.dumps(d, sort_keys=True, separators=(",", ":")).encode()


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
