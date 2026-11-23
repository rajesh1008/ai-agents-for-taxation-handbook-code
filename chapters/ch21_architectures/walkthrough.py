"""A rehearsal of the Carters' 2026 return through the state machine, with
every refusal printed, a crash and resume, and the timers run over the journal.

    python -m chapters.ch21_architectures.walkthrough
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from levy.arch.timers import overdue
from levy.arch.workflow import Workflow, WorkflowError

HERE = Path(__file__).parent
J = HERE / "walkthrough_journal.jsonl"


def attempt(wf, *args, **kw):
    try:
        st = wf.fire(*args, **kw)
        print(f"  {args[0]:<16} -> {st}")
    except WorkflowError as e:
        print(f"  {args[0]:<16} REFUSED: {e}")


def main():
    J.unlink(missing_ok=True)
    c = "carters-2026-rehearsal"
    wf = Workflow(c, J)
    print("Wed 3 Feb")
    attempt(wf, "readiness_check", {"missing": ["w2_emily_brightline"]}, "agent", f"{c}:ready:1",
            at="2027-02-03T09:10")
    attempt(wf, "prepare", {"engine_run_id": "r-0203"}, "agent", f"{c}:prepare:1", at="2027-02-03T09:11")
    print("Thu 4 Feb (W-2 received)")
    attempt(wf, "readiness_check", {"missing": []}, "agent", f"{c}:ready:1", at="2027-02-04T08:30")
    attempt(wf, "prepare", {"engine_run_id": "r-0204"}, "agent", f"{c}:prepare:1", at="2027-02-04T08:32")
    print("  -- runner restarts --")
    wf = Workflow(c, J)
    print(f"  resumed in state {wf.state}")
    attempt(wf, "prepare", {"engine_run_id": "r-0204"}, "agent", f"{c}:prepare:1", at="2027-02-04T08:40")
    attempt(wf, "review", {"reviewer": "Rebecca Lang"}, "agent", f"{c}:review:1", at="2027-02-04T08:41")
    attempt(wf, "review", {"reviewer": "Rebecca Lang"}, "person", f"{c}:review:1", at="2027-02-04T15:05")
    attempt(wf, "review", {"reviewer": "Rebecca Lang"}, "person", f"{c}:review:1", by="Rebecca Lang",
            at="2027-02-04T15:06")
    attempt(wf, "transmit", {}, "person", f"{c}:transmit:1", by="Owen", at="2027-02-04T15:10")
    print("Hollis rehearsal, prepared Mon 1 Feb and waiting")
    h = Workflow("hollis-2026-rehearsal", J)
    attempt(h, "readiness_check", {"missing": []}, "agent", "h:ready:1", at="2027-02-01T10:00")
    attempt(h, "prepare", {"engine_run_id": "r-0201"}, "agent", "h:prepare:1", at="2027-02-01T10:02")
    print("Timers at Thu 4 Feb 16:00")
    for o in overdue(J, datetime(2027, 2, 4, 16, 0)):
        print(f"  {o.case}: {o.state} for {o.waited_days} days -> {o.action} ({o.to})")
    print("Journal")
    for line in J.read_text().splitlines():
        print("  " + line)


if __name__ == "__main__":
    main()
