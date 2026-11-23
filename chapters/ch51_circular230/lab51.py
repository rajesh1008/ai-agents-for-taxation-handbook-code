"""Lab 51: fix the season, then break the check (Chapter 51).

Arm A replays Experiment 1 with the two fixes the team chose: the
gateway holds documents until the year's consent is signed (for the
model provider and for Pune), and the Pune viewer masks page images
(v2). The marketing use is left in, to show the audit still finds it.
Arm B is failure injection: the audit is run with the Chapter 23
purpose match (no tax year) on the fixed season and on the unfixed
one, to measure what a loose purpose match lets through. A third
arm applies the hold with the old viewer (v1).
Run: python3 -m chapters.ch51_circular230.lab51
"""
import json
from pathlib import Path

from levy.practice.consent_audit import audit
from chapters.ch51_circular230.consent_exp import (Strict, season,
                                                   summarise)

HERE = Path(__file__).parent


def main():
    out = {}
    for name, viewer, hold in (("unfixed", "v1", False),
                               ("fixed", "v2", True),
                               ("hold_only", "v1", True)):
        led, flows = season(viewer=viewer, hold=hold)
        for mode, lg in (("strict", Strict(led)), ("ch23", led)):
            s = summarise(audit(flows, lg))
            out[f"{name}|{mode}"] = s
            print(name, mode, s["findings"], s["by_source_rule"])
    (HERE / "lab51_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
