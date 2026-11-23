"""Annual report and evidence pack, 16 CFR 314.4(i) (Chapter 52).

The Qualified Individual reports in writing, at least annually, to the
board or equivalent governing body (for Ashgrove, the partners) on
(1) the overall status of the program and compliance with Part 314,
and (2) material matters: risk assessment, risk management and
control decisions, service provider arrangements, results of testing,
security events or violations and management's responses, and
recommendations for changes. The report is built from the checks'
own outputs; each claim points at an evidence item whose hash is in
the manifest, so the partners and the auditor read the same numbers.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

TOPICS = ["Overall status and compliance", "Risk assessment",
          "Risk management and control decisions",
          "Service provider arrangements", "Results of testing",
          "Security events and responses",
          "Recommendations for changes"]


@dataclass
class Evidence:
    name: str
    path: Path
    population: Optional[int] = None   # rows the check ran on
    source_count: Optional[int] = None  # rows in the system export

    def sha256(self) -> str:
        return hashlib.sha256(self.path.read_bytes()).hexdigest()

    def complete(self) -> Optional[bool]:
        if self.population is None or self.source_count is None:
            return None
        return self.population == self.source_count


@dataclass
class Report:
    period: str
    author: str
    sections: Dict[str, List[str]] = field(default_factory=dict)

    def add(self, topic: str, line: str) -> None:
        if topic not in TOPICS:
            raise KeyError(topic)
        self.sections.setdefault(topic, []).append(line)

    def missing(self) -> List[str]:
        return [t for t in TOPICS if not self.sections.get(t)]

    def markdown(self) -> str:
        out = [f"# Information security report, {self.period}",
               f"Prepared by {self.author}, Qualified Individual, "
               "for the partners (16 CFR 314.4(i)).", ""]
        for t in TOPICS:
            out.append(f"## {t}")
            for line in self.sections.get(t, ["(nothing reported)"]):
                out.append(f"- {line}")
            out.append("")
        return "\n".join(out)


def manifest(items: List[Evidence]) -> List[dict]:
    return [{"name": e.name, "file": e.path.name,
             "sha256": e.sha256(), "population": e.population,
             "source_count": e.source_count,
             "complete": e.complete()} for e in items]


def write_pack(report: Report, items: List[Evidence],
               out_dir: Path) -> Dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.md").write_text(report.markdown())
    m = manifest(items)
    (out_dir / "manifest.json").write_text(json.dumps(m, indent=1))
    return {"report": str(out_dir / "report.md"),
            "manifest": str(out_dir / "manifest.json")}
