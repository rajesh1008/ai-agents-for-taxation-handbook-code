"""Chapter 66: the pattern catalogue and its two experiments."""
import json
from pathlib import Path

from chapters.ch66_patterns import audit, catalogue

HERE = Path(__file__).resolve().parent.parent / "chapters" / "ch66_patterns"


def test_catalogue_names_real_tests():
    assert catalogue.check() == []
    assert len(catalogue.PATTERNS) == 40 and len(catalogue.ANTI) == 30


def test_every_scan_hit_is_reviewed():
    rows = [audit.verdict(h)[0] for h in audit.scan()]
    assert "unreviewed" not in rows
    assert len(rows) + len(audit.FIXED) == 117 + len(audit.ADDED_AFTER)


def test_scan_finds_each_tell_in_a_probe():
    src = ("from datetime import date\n"
           "def f(a):\n"
           "    t = date.today()\n"
           "    x = float(a) + round(a)\n"
           "    cap = 40000\n"
           "    llm = LLM(backend='xai')\n"
           "    try:\n        pass\n    except:\n        pass\n")
    tells = sorted({t for t, _, _ in
                    audit.scan_source(src, "levy/individual/probe.py",
                                      True)})
    assert tells == ["T1", "T2", "T3", "T4", "T5", "T6"]
    off_path = {t for t, _, _ in
                audit.scan_source(src, "levy/evals/probe.py", False)}
    assert off_path == {"T3", "T4", "T5"}


def test_mutation_record_has_one_known_survivor():
    d = json.loads((HERE / "mutate_results.json").read_text())
    assert [r["pattern"] for r in d["rows"] if not r["caught"]] == ["C04"]
    before = json.loads((HERE / "mutate_results_before.json").read_text())
    assert sorted(r["pattern"] for r in before["rows"]
                  if not r["caught"]) == ["C04", "C14"]
