"""A fact graph: tax rules as a directed acyclic graph over partial information.

Writable facts hold what the taxpayer or a document says. Derived facts are
expressions over other facts. Every result carries two things: a value (or
None when it cannot be known yet) and whether it is *complete*. A result is
complete when no missing fact could change it, which is also the test of
whether a question is still worth asking.

The design follows the public description of the IRS Direct File Fact Graph
(writable and derived facts, completeness, placeholders) and Catala's default
logic for exceptions, in plain Python with Decimal money.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from ..core.money import D

MISSING = None


@dataclass(frozen=True)
class Result:
    value: Any
    complete: bool

    def __repr__(self):
        v = "???" if self.value is None else self.value
        return f"Result({v}, {'complete' if self.complete else 'incomplete'})"


class RuleError(Exception):
    pass


class ConflictError(RuleError):
    """Two exceptions of equal priority both apply (Catala's 'conflict')."""


class CycleError(RuleError):
    pass


# --- expressions ----------------------------------------------------------
class Expr:
    def deps(self) -> List[str]:
        out = []
        for c in self.children():
            out += c.deps()
        return out

    def children(self) -> List["Expr"]:
        return []

    def eval(self, g: "Graph") -> Result:
        raise NotImplementedError

    def needs(self, g: "Graph") -> set:
        """Missing writable facts that could still change this expression.
        A complete expression needs nothing, which is how short-circuits
        (a false term in All, a zero in Mul) make questions irrelevant."""
        if self.eval(g).complete:
            return set()
        out = set()
        for c in self.children():
            out |= c.needs(g)
        return out


@dataclass
class Dep(Expr):
    path: str

    def deps(self):
        return [self.path]

    def eval(self, g):
        return g.get(self.path)

    def needs(self, g):
        if g.get(self.path).complete:
            return set()
        f = g.d.facts[self.path]
        return {self.path} if f.writable else f.expr.needs(g)


@dataclass
class Const(Expr):
    value: Any
    source: str = ""

    def eval(self, g):
        return Result(self.value, True)


def _all(rs):
    return all(r.complete for r in rs)


@dataclass
class Add(Expr):
    terms: List[Expr]

    def children(self):
        return self.terms

    def eval(self, g):
        rs = [t.eval(g) for t in self.terms]
        if any(r.value is None for r in rs):
            return Result(None, False)
        return Result(sum((D(r.value) for r in rs), D(0)), _all(rs))


@dataclass
class Sub(Expr):
    a: Expr
    b: Expr
    floor_zero: bool = False

    def children(self):
        return [self.a, self.b]

    def eval(self, g):
        ra, rb = self.a.eval(g), self.b.eval(g)
        if ra.value is None or rb.value is None:
            return Result(None, False)
        v = D(ra.value) - D(rb.value)
        if self.floor_zero and v < 0:
            v = D(0)
        return Result(v, ra.complete and rb.complete)


@dataclass
class Mul(Expr):
    a: Expr
    b: Expr

    def children(self):
        return [self.a, self.b]

    def eval(self, g):
        ra, rb = self.a.eval(g), self.b.eval(g)
        if ra.complete and ra.value is not None and D(ra.value) == 0:
            return Result(D(0), True)            # zero times anything
        if ra.value is None or rb.value is None:
            return Result(None, False)
        return Result(D(ra.value) * D(rb.value), ra.complete and rb.complete)


@dataclass
class Min(Expr):
    terms: List[Expr]

    def children(self):
        return self.terms

    def eval(self, g):
        rs = [t.eval(g) for t in self.terms]
        if any(r.value is None for r in rs):
            return Result(None, False)
        return Result(min(D(r.value) for r in rs), _all(rs))


@dataclass
class Max(Expr):
    terms: List[Expr]

    def children(self):
        return self.terms

    def eval(self, g):
        rs = [t.eval(g) for t in self.terms]
        if any(r.value is None for r in rs):
            return Result(None, False)
        return Result(max(D(r.value) for r in rs), _all(rs))


@dataclass
class Round(Expr):
    """Half up to whole units (the form instructions' rule) or to
    `places` decimals (0.01 for invoice tax amounts)."""
    a: Expr
    places: int = 0

    def children(self):
        return [self.a]

    def eval(self, g):
        r = self.a.eval(g)
        if r.value is None:
            return r
        q = Decimal(1).scaleb(-self.places)
        return Result(D(r.value).quantize(q, ROUND_HALF_UP), r.complete)


@dataclass
class All(Expr):
    """True when every term is true. Complete as soon as one term is a
    complete False, because nothing missing can change the answer."""
    terms: List[Expr]

    def children(self):
        return self.terms

    def eval(self, g):
        rs = [t.eval(g) for t in self.terms]
        if any(r.complete and r.value is False for r in rs):
            return Result(False, True)
        if all(r.complete for r in rs):
            return Result(all(r.value for r in rs), True)
        return Result(None, False)


@dataclass
class Any_(Expr):
    terms: List[Expr]

    def children(self):
        return self.terms

    def eval(self, g):
        rs = [t.eval(g) for t in self.terms]
        if any(r.complete and r.value is True for r in rs):
            return Result(True, True)
        if all(r.complete for r in rs):
            return Result(any(r.value for r in rs), True)
        return Result(None, False)


@dataclass
class Not(Expr):
    a: Expr

    def children(self):
        return [self.a]

    def eval(self, g):
        r = self.a.eval(g)
        return Result(None if r.value is None else not r.value, r.complete)


@dataclass
class Cmp(Expr):
    a: Expr
    op: str
    b: Expr

    OPS = {"<": lambda x, y: x < y, "<=": lambda x, y: x <= y,
           ">": lambda x, y: x > y, ">=": lambda x, y: x >= y,
           "==": lambda x, y: x == y, "!=": lambda x, y: x != y}

    def children(self):
        return [self.a, self.b]

    def eval(self, g):
        ra, rb = self.a.eval(g), self.b.eval(g)
        if ra.value is None or rb.value is None:
            return Result(None, False)
        return Result(self.OPS[self.op](ra.value, rb.value),
                      ra.complete and rb.complete)


@dataclass
class If(Expr):
    """Only the branch the condition selects is evaluated, so facts used
    only by the other branch are irrelevant and never asked for."""
    cond: Expr
    then: Expr
    else_: Expr

    def children(self):
        return [self.cond, self.then, self.else_]

    def eval(self, g):
        c = self.cond.eval(g)
        if c.value is None:
            return Result(None, False)
        r = (self.then if c.value else self.else_).eval(g)
        return Result(r.value, r.complete and c.complete)

    def needs(self, g):
        c = self.cond.eval(g)
        if c.complete:
            return (self.then if c.value else self.else_).needs(g)
        return self.cond.needs(g) | self.then.needs(g) | self.else_.needs(g)


@dataclass
class Lookup(Expr):
    """A parameter table keyed by another fact, e.g. standard deduction
    by filing status. The table carries its source."""
    table: Dict[Any, Any]
    key: Expr
    source: str = ""

    def children(self):
        return [self.key]

    def eval(self, g):
        k = self.key.eval(g)
        if k.value is None:
            return Result(None, False)
        if k.value not in self.table:
            raise RuleError(f"no entry for {k.value!r} in table ({self.source})")
        return Result(self.table[k.value], k.complete)


@dataclass
class Call(Expr):
    """A named Python function over the values of other expressions, for
    computations that are tables in themselves (rate schedules, worksheets)."""
    fn: Callable
    args: List[Expr]
    name: str = ""

    def children(self):
        return self.args

    def eval(self, g):
        rs = [a.eval(g) for a in self.args]
        if any(r.value is None for r in rs):
            return Result(None, False)
        return Result(self.fn(*[r.value for r in rs]), _all(rs))


@dataclass
class Exc:
    """One exception: when `cond` holds, `value` applies. `label` names the
    provision, so a conflict report says which two rules collided."""
    cond: Expr
    value: Expr
    label: str


@dataclass
class Default(Expr):
    """Catala-style default logic: the base applies unless an exception
    does. Exceptions are of equal priority: if two apply at once, that is
    a conflict in the rules, reported and never resolved silently. Give an
    exception priority over another by nesting a Default inside it."""
    base: Expr
    exceptions: List[Exc]

    def children(self):
        out = [self.base]
        for e in self.exceptions:
            out += [e.cond, e.value]
        return out

    def eval(self, g):
        applies, unknown = [], False
        for e in self.exceptions:
            c = e.cond.eval(g)
            if c.value is None:
                unknown = True
            elif c.value:
                applies.append((e, c))
        if len(applies) > 1:
            raise ConflictError(
                "conflicting exceptions: " + ", ".join(e.label for e, _ in applies))
        if unknown:
            return Result(None, False)
        if applies:
            e, c = applies[0]
            r = e.value.eval(g)
            return Result(r.value, r.complete and c.complete)
        return self.base.eval(g)

    def needs(self, g):
        if self.eval(g).complete:
            return set()
        out, some_applies = set(), False
        for e in self.exceptions:
            c = e.cond.eval(g)
            out |= e.cond.needs(g)
            if c.value is None or c.value:      # may apply: its value matters
                out |= e.value.needs(g)
            some_applies |= bool(c.complete and c.value)
        if not some_applies:
            out |= self.base.needs(g)
        return out


# --- facts and the dictionary ---------------------------------------------
TYPES = {"dollar", "bool", "int", "enum", "rate", "text"}


@dataclass
class Fact:
    path: str
    type: str
    writable: bool = False
    expr: Optional[Expr] = None
    source: str = ""                # form line or provision this fact implements
    placeholder: Any = None         # value used while incomplete, if any
    choices: Tuple = ()             # for enum facts

    def __post_init__(self):
        if self.type not in TYPES:
            raise RuleError(f"{self.path}: unknown type {self.type}")
        if self.writable == (self.expr is not None):
            raise RuleError(f"{self.path}: a fact is writable or derived, not both")
        if not self.writable and not self.source:
            raise RuleError(f"{self.path}: a derived fact needs a source")


class FactDictionary:
    def __init__(self, name: str):
        self.name = name
        self.facts: Dict[str, Fact] = {}

    def add(self, fact: Fact) -> Fact:
        if fact.path in self.facts:
            raise RuleError(f"duplicate fact {fact.path}")
        self.facts[fact.path] = fact
        return fact

    def writable(self, path, type, source="", **kw):
        return self.add(Fact(path, type, writable=True, source=source, **kw))

    def derived(self, path, type, expr, source, placeholder=None):
        return self.add(Fact(path, type, expr=expr, source=source,
                             placeholder=placeholder))

    def deps(self, path) -> List[str]:
        f = self.facts[path]
        return [] if f.writable else f.expr.deps()

    def validate(self) -> List[str]:
        """Every dependency exists and the graph has no cycle. Returns the
        facts in an order where each comes after everything it uses."""
        for p, f in self.facts.items():
            for d in self.deps(p):
                if d not in self.facts:
                    raise RuleError(f"{p} depends on unknown fact {d}")
        order, state = [], {}

        def visit(p, stack):
            if state.get(p) == 2:
                return
            if state.get(p) == 1:
                raise CycleError(" -> ".join(stack + [p]))
            state[p] = 1
            for d in self.deps(p):
                visit(d, stack + [p])
            state[p] = 2
            order.append(p)
        for p in self.facts:
            visit(p, [])
        return order


class Graph:
    """A dictionary plus the writable values known so far."""

    def __init__(self, dictionary: FactDictionary, values: Dict[str, Any] = None):
        dictionary.validate()
        self.d = dictionary
        self.values: Dict[str, Any] = {}
        self._memo: Dict[str, Result] = {}
        for k, v in (values or {}).items():
            self.set(k, v)

    def set(self, path: str, value: Any) -> None:
        f = self.d.facts.get(path)
        if f is None:
            raise RuleError(f"unknown fact {path}")
        if not f.writable:
            raise RuleError(f"{path} is derived; it cannot be set")
        self.values[path] = _coerce(f, value)
        self._memo.clear()

    def erase(self, path: str) -> None:
        self.values.pop(path, None)
        self._memo.clear()

    def get(self, path: str) -> Result:
        if path in self._memo:
            return self._memo[path]
        f = self.d.facts[path]
        if f.writable:
            r = (Result(self.values[path], True) if path in self.values
                 else Result(f.placeholder, False))
        else:
            r = f.expr.eval(self)
            if r.value is None and f.placeholder is not None:
                r = Result(f.placeholder, False)
        self._memo[path] = r
        return r

    def missing(self, path: str) -> List[str]:
        """Writable facts that are unknown AND could still change `path`:
        the questions worth asking next, and no others."""
        f = self.d.facts[path]
        if self.get(path).complete:
            return []
        if f.writable:
            return [path]
        return sorted(f.expr.needs(self))

    def explain(self, path: str, depth: int = 0, max_depth: int = 4) -> List[str]:
        """An indented trace: each fact, its value, completeness and source."""
        f = self.d.facts[path]
        r = self.get(path)
        v = "???" if r.value is None else r.value
        mark = "" if r.complete else "  (incomplete)"
        lines = [f"{'  ' * depth}{path} = {v}{mark}  [{f.source}]"]
        if depth < max_depth and not f.writable:
            for d in dict.fromkeys(self.d.deps(path)):
                lines += self.explain(d, depth + 1, max_depth)
        return lines


def _coerce(f: Fact, v):
    if f.type in ("dollar", "rate"):
        return D(v)
    if f.type == "bool":
        if not isinstance(v, bool):
            raise RuleError(f"{f.path} expects True or False, got {v!r}")
        return v
    if f.type == "int":
        if isinstance(v, bool) or not isinstance(v, int):
            raise RuleError(f"{f.path} expects an integer, got {v!r}")
        return v
    if f.type == "enum":
        if f.choices and v not in f.choices:
            raise RuleError(f"{f.path}: {v!r} not in {f.choices}")
        return v
    return v
