"""Tool design rules as a linter. A tool spec is what a model sees (name,
description, input schema) plus what the firm knows (effect class, whether the
tool is idempotent). The linter checks the rules of Chapter 22: narrow, typed,
idempotent, explicit about money and years."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List

from levy.agents.autonomy import Effect

NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")      # MCP 2025-11-25 tool-name guidance
VAGUE = {"data", "info", "stuff", "handle", "process", "manage", "do", "run_query", "execute"}
MONEY_WORDS = ("amount", "income", "wages", "balance", "tax", "price", "total")


@dataclass
class ToolSpec:
    name: str
    description: str
    input_schema: dict
    effect: Effect
    idempotent: bool = False
    output_schema: dict | None = None


@dataclass
class Finding:
    rule: str
    detail: str


def lint(t: ToolSpec) -> List[Finding]:
    f: List[Finding] = []
    if not NAME_RE.match(t.name):
        f.append(Finding("name", "use 1-128 of A-Z a-z 0-9 _ . -"))
    if set(re.split(r"[_.-]", t.name.lower())) & VAGUE:
        f.append(Finding("narrow", f"'{t.name}' names no specific action"))
    if len(t.description.split()) < 8:
        f.append(Finding("describe", "say what it does, what it returns and when to use it"))
    props: Dict[str, dict] = t.input_schema.get("properties", {})
    req = set(t.input_schema.get("required", []))
    if t.input_schema.get("type") != "object":
        f.append(Finding("typed", "input schema must be an object"))
    if props and t.input_schema.get("additionalProperties", True) is not False:
        f.append(Finding("typed", "set additionalProperties: false"))
    for k, p in props.items():
        if "type" not in p and "enum" not in p:
            f.append(Finding("typed", f"'{k}' has no type"))
        if k in ("query", "sql", "command", "code") and t.effect != Effect.READ:
            f.append(Finding("narrow", f"free-form '{k}' on a tool that changes state"))
        if any(w in k for w in MONEY_WORDS) and p.get("type") == "number":
            f.append(Finding("money", f"'{k}' should be a decimal string, never a float"))
        if k == "tax_year" and not ("minimum" in p or "enum" in p or "const" in p):
            f.append(Finding("years", "bound tax_year with enum, const or minimum/maximum"))
        if k not in req and k in ("client_id", "tax_year"):
            f.append(Finding("scope", f"'{k}' must be required"))
    if t.effect in (Effect.DRAFT, Effect.COMMUNICATE, Effect.FILE, Effect.MONEY):
        if "idempotency_key" not in props or "idempotency_key" not in req:
            f.append(Finding("idempotent", "a tool with side effects needs a required idempotency_key"))
    if t.effect in (Effect.FILE, Effect.MONEY):
        f.append(Finding("never_autonomous", "FILE and MONEY tools are never exposed to an agent"))
    if t.output_schema is None:
        f.append(Finding("output", "declare an output schema so results can be validated"))
    return f
