"""What changed between two rule packs: parameters, sources and facts.

A reviewer signs off a new year's pack by reading this diff, not the
whole pack: every changed number with its old and new source, every
fact added or removed, and every fact whose expression changed shape.
"""
from __future__ import annotations

from typing import Dict, List

from .pack import RulePack


def _flatten(prefix, v, out):
    if isinstance(v, dict):
        for k in v:
            _flatten(f"{prefix}.{k}", v[k], out)
    elif isinstance(v, (list, tuple)) and v and isinstance(v[0], tuple):
        for i, row in enumerate(v):
            _flatten(f"{prefix}[{i}]", row, out)
    else:
        out[prefix] = v
    return out


def _shape(expr) -> str:
    """The expression with constants blanked, so a changed number in a
    Const does not count as a changed rule."""
    from .factgraph import Const, Dep
    if expr is None:
        return "writable"
    if isinstance(expr, Const):
        return "Const"
    if isinstance(expr, Dep):
        return f"Dep({expr.path})"
    kids = ",".join(_shape(c) for c in expr.children())
    return f"{type(expr).__name__}({kids})"


def diff(old: RulePack, new: RulePack) -> Dict[str, List]:
    a = {}
    b = {}
    for k, p in old.params.items():
        _flatten(k, p.value, a)
    for k, p in new.params.items():
        _flatten(k, p.value, b)
    changed = [(k, a[k], b[k]) for k in sorted(a.keys() & b.keys())
               if str(a[k]) != str(b[k])]
    srcs = [(k, old.params[k].source, new.params[k].source)
            for k in sorted(old.params.keys() & new.params.keys())]
    da, db = old.build(), new.build()
    added = sorted(db.facts.keys() - da.facts.keys())
    removed = sorted(da.facts.keys() - db.facts.keys())
    reshaped = sorted(p for p in da.facts.keys() & db.facts.keys()
                      if _shape(da.facts[p].expr) != _shape(db.facts[p].expr))
    return {"changed": changed, "added_params": sorted(b.keys() - a.keys()),
            "removed_params": sorted(a.keys() - b.keys()), "sources": srcs,
            "facts_added": added, "facts_removed": removed,
            "facts_reshaped": reshaped}
