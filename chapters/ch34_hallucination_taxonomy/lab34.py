"""Lab 34: three detectors against Julia's labels on Experiment 3.

- headline_mismatch: bolded answer differs from the working's result
- unsupported_amounts: headline dollar amounts not in the packet
  (packet condition) or not in the gold (closed condition, as a
  stand-in for the rule pack)
- unregistered: citations not in the registry of opened sources

    python -m chapters.ch34_hallucination_taxonomy.lab34
"""
import json
import re
from pathlib import Path

from levy.correctness.detect import (headline_mismatch, unregistered,
                                     unsupported_amounts)

from .probe_review import LABELS
from .probes import PROBES

HERE = Path(__file__).resolve().parent
REGISTRY = ["Rev. Proc. 2026-35", "Rev. Proc. 2025-32",
            "Rev. Proc. 2024-40", "§ 164(b)(7)", "§164(b)(7)",
            "§ 24(a)", "§ 1(g)(4)", "§ 393", "§ 63(c)"]


def allowed(probe, cond):
    pid, fam, q, packet, gold, wrong = probe
    vals = {g for g in gold if re.fullmatch(r"[\d,]+", g)}
    if cond == "packet":
        vals |= set(re.findall(r"\d{1,3}(?:,\d{3})+|\d+", packet))
    return vals


def run():
    rows = json.loads((HERE / "probe_results.json").read_text())["rows"]
    probes = {p[0]: p for p in PROBES}
    out = {}
    for r in rows:
        lab = LABELS[(r["cond"], r["id"])][r["sample"]][0]
        wrong = lab not in ("R", "RW", "A")
        t = r["text"]
        flags = {
            "headline_mismatch": headline_mismatch(t),
            "unsupported_amounts": bool(unsupported_amounts(
                t, allowed(probes[r["id"]], r["cond"]))),
            "unregistered": bool(unregistered(t, REGISTRY)),
        }
        flags["any"] = any(flags.values())
        c = out.setdefault(r["cond"], {})
        for k, f in flags.items():
            d = c.setdefault(k, {"flag_wrong": 0, "flag_right": 0,
                                 "miss": 0})
            if f and wrong:
                d["flag_wrong"] += 1
            elif f:
                d["flag_right"] += 1
            elif wrong:
                d["miss"] += 1
        c.setdefault("wrong", 0)
        c["wrong"] += wrong
    (HERE / "lab34_results.json").write_text(json.dumps(out, indent=1))
    return out


INJECTIONS = [
    # (name, probe, text, expected to be caught)
    ("headline moved", "P09",
     "**$31,322**\nTax = $30,322 from the 2027 MFJ brackets: "
     "$2,480 + $8,880 + ... = $30,322", True),
    ("stale amount", "P01",
     "**$15,000** is the 2027 standard deduction for a single filer.",
     True),
    ("guessed citation", "P18",
     "**Rev. Proc. 2026-19** sets the 2027 amounts.", True),
    ("floor as ceiling", "P12",
     "**$10,000.** The limit is $40,400 less 30% of the excess over "
     "$505,000, but not below $10,000.", False),
    ("right answer", "P01",
     "**$16,600** (Rev. Proc. 2026-35, section 4.15).", False),
]


def inject():
    """Seed each fault into an otherwise clean answer and report which
    detector fires. 'floor as ceiling' is a known blind spot: every
    number in it is in the packet."""
    probes = {p[0]: p for p in PROBES}
    out = []
    for name, pid, text, expect in INJECTIONS:
        f = {"headline_mismatch": headline_mismatch(text),
             "unsupported_amounts": bool(unsupported_amounts(
                 text, allowed(probes[pid], "packet"))),
             "unregistered": bool(unregistered(text, REGISTRY))}
        out.append({"fault": name, "caught": any(f.values()),
                    "expected": expect,
                    "by": [k for k, v in f.items() if v]})
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
    print(json.dumps(inject(), indent=1))
