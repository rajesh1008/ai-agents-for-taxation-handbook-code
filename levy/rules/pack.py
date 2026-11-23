"""Rule packs: one jurisdiction, one tax year, every parameter with its source."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Callable, Dict, List

from .factgraph import FactDictionary


@dataclass(frozen=True)
class Param:
    value: Any
    source: str


@dataclass
class RulePack:
    jurisdiction: str              # "us", "us-in", "in-gst", "gb-vat"
    year: int                      # tax year (or the year the rates apply from)
    title: str
    applies_from: date
    applies_to: date
    params: Dict[str, Param]
    builder: Callable[["RulePack", FactDictionary], None]
    requires: List[str] = field(default_factory=list)   # packs it builds on
    reviewed_by: str = ""

    def p(self, name):
        return self.params[name].value

    def src(self, name):
        return self.params[name].source

    def build(self, d: FactDictionary | None = None) -> FactDictionary:
        d = d or FactDictionary(f"{self.jurisdiction}:{self.year}")
        self.builder(self, d)
        return d

    def unsourced(self) -> List[str]:
        return [k for k, v in self.params.items() if not v.source]


REGISTRY: Dict[tuple, RulePack] = {}


def register(pack: RulePack) -> RulePack:
    if pack.unsourced():
        raise ValueError(f"{pack.jurisdiction}:{pack.year} has unsourced "
                         f"parameters: {pack.unsourced()}")
    REGISTRY[(pack.jurisdiction, pack.year)] = pack
    return pack


def get_pack(jurisdiction: str, year: int) -> RulePack:
    try:
        return REGISTRY[(jurisdiction, year)]
    except KeyError:
        raise KeyError(f"no rule pack for {jurisdiction} {year}; Levy does "
                       f"not reuse another year's rules") from None
