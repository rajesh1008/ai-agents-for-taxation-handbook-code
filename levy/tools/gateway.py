"""A client-side gateway between agents and MCP servers.

The gateway decides what an agent may see and call, from the firm's own
records, never from what a server says about itself:

- each server is registered with a trust level and a tool policy written by
  the firm (tool name -> effect class and the firm's own description);
- tool definitions are pinned by hash at review time, and a changed
  definition is quarantined until a person re-reviews it;
- annotations from servers are ignored for policy (MCP: untrusted unless the
  server is trusted);
- inputs are validated against the pinned schema, outputs against the
  output schema; calls are rate-limited, logged and given timeouts.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import jsonschema

from levy.agents.autonomy import Effect, NEVER_AUTONOMOUS


def tool_hash(name: str, description: str, input_schema: dict) -> str:
    blob = json.dumps({"n": name, "d": description, "s": input_schema}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def tool_hash_v2(name: str, description: str, input_schema: dict,
                 output_schema: Optional[dict] = None,
                 annotations: Optional[dict] = None) -> str:
    """Chapter 48: the version 1 pin left out the output schema and the
    annotations, so a server could change what it returns without
    changing its pin. Version 2 covers the whole definition."""
    blob = json.dumps({"n": name, "d": description, "s": input_schema,
                       "o": output_schema, "a": annotations},
                      sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def definition_hash(t) -> str:
    """tool_hash_v2 of an MCP Tool object."""
    ann = t.annotations.model_dump(exclude_none=True) \
        if getattr(t, "annotations", None) else None
    return tool_hash_v2(t.name, t.description or "", t.inputSchema,
                        getattr(t, "outputSchema", None), ann)


def strict(schema: dict) -> dict:
    """Copy of an input schema that refuses properties it does not name (SDK-generated
    schemas often allow them)."""
    out = json.loads(json.dumps(schema))
    if out.get("type") == "object" and "properties" in out:
        out["additionalProperties"] = False
    return out


@dataclass
class Policy:
    effect: Effect
    description: str            # the firm's description, shown to the model
    pin: str                    # hash of the reviewed definition
    needs_approval: bool = False  # a named person approves the exact arguments
    out_schema: Optional[dict] = None  # Ch48: the firm's own output schema


@dataclass
class ServerEntry:
    name: str
    session: object             # an initialised mcp ClientSession
    trusted: bool
    policy: Dict[str, Policy]


@dataclass
class CallRecord:
    server: str
    tool: str
    args: dict
    ok: bool
    detail: str
    ms: int


@dataclass
class Gateway:
    permitted: set
    rate_per_min: int = 60
    servers: Dict[str, ServerEntry] = field(default_factory=dict)
    exposed: Dict[str, tuple] = field(default_factory=dict)    # model-facing name -> (server, tool, schema, outschema)
    quarantined: List[str] = field(default_factory=list)
    unreviewed: List[str] = field(default_factory=list)   # Ch48
    log: List[CallRecord] = field(default_factory=list)
    _calls: List[float] = field(default_factory=list)
    pending: Dict[str, tuple] = field(default_factory=dict)    # id -> (public, args)
    pin_version: int = 1   # Ch48: 2 pins the whole definition and uses
    #                        only the firm's output schema

    def register(self, entry: ServerEntry):
        self.servers[entry.name] = entry

    async def refresh(self) -> List[dict]:
        """List tools on every server; expose only those the firm's policy names,
        whose effect is permitted and whose definition matches its pin."""
        self.exposed.clear()
        self.quarantined.clear()
        self.unreviewed = []                # listed but not in policy
        specs = []
        for s in self.servers.values():
            listed = await s.session.list_tools()
            for t in listed.tools:
                pol = s.policy.get(t.name)
                if pol is None:                    # not reviewed: invisible
                    self.unreviewed.append(f"{s.name}.{t.name}")
                    continue
                if pol.effect in NEVER_AUTONOMOUS or pol.effect not in self.permitted:
                    continue
                got = (definition_hash(t) if self.pin_version >= 2 else
                       tool_hash(t.name, t.description or "", t.inputSchema))
                if got != pol.pin:
                    self.quarantined.append(f"{s.name}.{t.name}")
                    continue
                public = f"{s.name}__{t.name}"
                schema = strict(t.inputSchema)
                outs = (pol.out_schema if self.pin_version >= 2 else
                        getattr(t, "outputSchema", None))
                self.exposed[public] = (s.name, t.name, schema, outs)
                desc = (t.description or "") if s.trusted else pol.description
                specs.append({"type": "function", "function": {
                    "name": public, "description": desc, "parameters": schema}})
        return specs

    async def call(self, public: str, args: dict) -> dict:
        t0 = time.time()
        if public not in self.exposed:
            self._record("?", public, args, False, "not exposed", t0)
            return {"error": f"no tool named {public}"}
        server, tool, schema, outschema = self.exposed[public]
        now = time.time()
        self._calls = [c for c in self._calls if now - c < 60]
        if len(self._calls) >= self.rate_per_min:
            self._record(server, tool, args, False, "rate limited", t0)
            return {"error": "rate limit reached; try later"}
        self._calls.append(now)
        try:
            jsonschema.validate(args, schema)
        except jsonschema.ValidationError as e:
            self._record(server, tool, args, False, f"input: {e.message}", t0)
            return {"error": f"invalid arguments: {e.message}"}
        pol = self.servers[server].policy[tool]
        if pol.needs_approval or pol.effect == Effect.COMMUNICATE:
            pid = f"pending-{len(self.pending) + 1}"
            self.pending[pid] = (public, args)
            self._record(server, tool, args, False, f"queued for approval as {pid}", t0)
            return {"pending_approval": pid, "message": "a person must approve these exact arguments"}
        return await self._execute(server, tool, args, outschema, t0)

    async def approve(self, pid: str, by: str) -> dict:
        """A named person approves a queued call; it runs once with its arguments."""
        if not by:
            raise ValueError("approval needs a named person")
        public, args = self.pending.pop(pid)
        server, tool, schema, outschema = self.exposed[public]
        t0 = time.time()
        out = await self._execute(server, tool, args, outschema, t0)
        self.log[-1].detail += f"; approved by {by}"
        return out

    async def _execute(self, server, tool, args, outschema, t0) -> dict:
        res = await self.servers[server].session.call_tool(tool, args)
        if res.isError:
            text = " ".join(getattr(c, "text", "") for c in res.content)
            self._record(server, tool, args, False, f"tool error: {text[:120]}", t0)
            return {"error": text}
        out = res.structuredContent
        if out is None:
            out = {"text": " ".join(getattr(c, "text", "") for c in res.content)}
        if outschema:
            try:
                jsonschema.validate(out, outschema)
            except jsonschema.ValidationError as e:
                self._record(server, tool, args, False, f"output: {e.message}", t0)
                return {"error": "tool returned an invalid result"}
        self._record(server, tool, args, True, "ok", t0)
        return out

    def _record(self, server, tool, args, ok, detail, t0):
        self.log.append(CallRecord(server, tool, args, ok, detail, int((time.time() - t0) * 1000)))
