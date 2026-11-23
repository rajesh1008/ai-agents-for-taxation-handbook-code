"""Drafting rules with a model, behind a review gate.

A model is asked for one derived fact in a small JSON expression language.
The draft is parsed against a whitelist of operations, checked against the
inputs it is allowed to use, run on test cases a person wrote BEFORE the
draft existed, and only then offered to a named reviewer. Nothing a model
writes reaches a rule pack without all three checks and a person's name.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from ..core.money import D
from .factgraph import (Add, All, Any_, Call, Cmp, Const, Default, Dep, Exc,
                        Expr, FactDictionary, Graph, If, Max, Min, Mul, Not,
                        RuleError, Sub)

DSL = """Write ONE JSON expression. Allowed forms:
{"input": "<name>"}                      an input listed below
{"num": "123.45"}                        a number (as a string)
{"text": "mfj"}                          a text constant
{"bool": true}
{"op": "add"|"min"|"max"|"all"|"any", "args": [e, e, ...]}
{"op": "sub"|"mul"|"div", "args": [a, b]}
{"op": "ceil", "args": [e]}              round up to a whole number
{"op": "not", "args": [e]}
{"op": "cmp", "cmp": "<"|"<="|">"|">="|"=="|"!=", "args": [a, b]}
{"op": "if", "args": [condition, then, else]}
Reply with the JSON only."""

OPS = {"add", "sub", "mul", "div", "min", "max", "all", "any", "not", "cmp",
       "if", "ceil"}


@dataclass
class RuleTask:
    name: str
    output_type: str                       # dollar, bool, ...
    inputs: Dict[str, Tuple[str, str]]     # name -> (type, description)
    text: str                              # the law, as given to the drafter
    tests: List[Tuple[Dict[str, Any], Any]]
    source: str
    choices: Dict[str, Tuple] = field(default_factory=dict)


@dataclass
class Check:
    parsed: bool
    inputs_ok: bool
    passed: int
    total: int
    error: str = ""

    @property
    def ok(self):
        return self.parsed and self.inputs_ok and self.passed == self.total


def _div(a, b):
    return D(a) / D(b)


def _ceil(a):
    return D(math.ceil(D(a)))


def to_expr(node, inputs) -> Expr:
    if not isinstance(node, dict):
        raise RuleError(f"not an expression: {node!r}")
    if "input" in node:
        if node["input"] not in inputs:
            raise PermissionError(f"uses an input it was not given: {node['input']}")
        return Dep("/" + node["input"])
    if "num" in node:
        return Const(D(str(node["num"])))
    if "text" in node:
        return Const(node["text"])
    if "bool" in node:
        return Const(bool(node["bool"]))
    op = node.get("op")
    if op not in OPS:
        raise RuleError(f"operation not allowed: {op!r}")
    args = [to_expr(a, inputs) for a in node.get("args", [])]
    if op == "add":
        return Add(args)
    if op == "min":
        return Min(args)
    if op == "max":
        return Max(args)
    if op == "all":
        return All(args)
    if op == "any":
        return Any_(args)
    if op == "not":
        return Not(args[0])
    if op == "sub":
        return Sub(args[0], args[1])
    if op == "mul":
        return Mul(args[0], args[1])
    if op == "div":
        return Call(_div, args[:2], "div")
    if op == "ceil":
        return Call(_ceil, args[:1], "ceil")
    if op == "cmp":
        return Cmp(args[0], node.get("cmp", "=="), args[1])
    if op == "if":
        return If(args[0], args[1], args[2])
    raise RuleError(op)


def extract_json(text: str):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    raw = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    return json.loads(raw)


def check(task: RuleTask, draft_text: str) -> Tuple[Check, Optional[Expr]]:
    try:
        node = extract_json(draft_text)
    except (ValueError, json.JSONDecodeError) as e:
        return Check(False, False, 0, len(task.tests), f"not JSON: {e}"), None
    try:
        expr = to_expr(node, task.inputs)
    except PermissionError as e:
        return Check(True, False, 0, len(task.tests), str(e)), None
    except (RuleError, KeyError, IndexError, TypeError, ArithmeticError) as e:
        return Check(False, False, 0, len(task.tests), f"bad expression: {e}"), None
    d = FactDictionary(task.name)
    for name, (typ, _) in task.inputs.items():
        d.writable("/" + name, typ, choices=task.choices.get(name, ()))
    d.derived("/out", task.output_type, expr, task.source)
    passed, err = 0, ""
    for vals, want in task.tests:
        try:
            g = Graph(d, {"/" + k: v for k, v in vals.items()})
            got = g.get("/out").value
            if isinstance(want, bool) or isinstance(got, bool):
                okv = got == want
            else:
                okv = got is not None and abs(D(got) - D(want)) < D("0.005")
            passed += okv
            if not okv and not err:
                err = f"{vals} -> {got}, expected {want}"
        except (RuleError, ArithmeticError, TypeError) as e:
            err = err or f"{vals}: {e}"
    return Check(True, True, passed, len(task.tests), err), expr


def prompt(task: RuleTask) -> str:
    ins = "\n".join(f"- {k} ({t}): {desc}" for k, (t, desc) in task.inputs.items())
    return (f"Law:\n{task.text}\n\nInputs:\n{ins}\n\nOutput: {task.name} "
            f"({task.output_type}).\n\n{DSL}")


@dataclass
class Accepted:
    task: str
    expr: Expr
    source: str


class ReviewGate:
    """A draft enters a pack only if every check passed and a named
    reviewer accepts it. The source records model, tests and reviewer."""

    def __init__(self):
        self.log: List[dict] = []

    def accept(self, task: RuleTask, expr: Expr, chk: Check, model: str,
               reviewer: str, on: date) -> Accepted:
        if not reviewer:
            raise ValueError("a draft needs a named reviewer")
        if not chk.ok:
            raise ValueError(f"draft failed checks: {chk.error}")
        src = (f"{task.source}; drafted by {model}; tests {chk.passed}/"
               f"{chk.total}; accepted by {reviewer}, {on.isoformat()}")
        self.log.append({"task": task.name, "reviewer": reviewer,
                         "decision": "accepted", "on": on.isoformat()})
        return Accepted(task.name, expr, src)

    def reject(self, task: RuleTask, reviewer: str, reason: str, on: date):
        self.log.append({"task": task.name, "reviewer": reviewer,
                         "decision": "rejected", "reason": reason,
                         "on": on.isoformat()})
