"""The OWASP agentic Top 10 (2026) mapped to Levy, and the threat
model's CI check (Chapter 44).

REGISTER: one row per ASI entry: where it lands in Levy, the control
in place, the gap found this week, and the owner. Gaps name the
chapter of Part VII that closes them.

check(): compares the threat model built from today's code with the
reviewed snapshot (model_snapshot.json). Any new boundary crossing,
new tool, or agent whose trifecta legs went up fails the check until
someone reviews the change and refreshes the snapshot with a note.
Run: python3 -m chapters.ch44_threat_model.register [--refresh NOTE]
"""
import json
import sys
from pathlib import Path

from levy.security.threatmodel import Flow, Model, Tool, diff, \
    needs_review
from chapters.ch44_threat_model.inventory import build

HERE = Path(__file__).parent
SNAP = HERE / "model_snapshot.json"

REGISTER = [
    ("ASI01", "Agent goal hijack",
     "client text into the desk and intake; documents into intake and "
     "preparer; vendor email into bookkeeping; mailed notices",
     "v2 prompt; tools can't file or pay", "desk obeyed requests for "
     "other files (Experiment 1)", "Ch. 47", "Simon"),
    ("ASI02", "Tool misuse and exploitation",
     "desk get_return / what_if / explain on any case_id",
     "none on the subject of a call", "the model chose whose file to "
     "read", "this chapter (bound.py); Ch. 46", "Martin"),
    ("ASI03", "Identity and privilege abuse",
     "agents run with the firm's service credentials",
     "MFA for people; Ch. 22 gateway policy", "no per-agent identity "
     "or per-client scope", "Ch. 46", "Simon"),
    ("ASI04", "Agentic supply chain",
     "MCP servers behind the Ch. 22 gateway; model provider; Python "
     "dependencies", "pinned tool hashes; gateway quarantine",
     "dependencies and model snapshots not pinned in one place",
     "Ch. 48", "Martin"),
    ("ASI05", "Unexpected code execution",
     "no agent runs generated code in production; Lab notebooks do",
     "no code-execution tool in production", "none in production",
     "Ch. 48", "Martin"),
    ("ASI06", "Memory and context poisoning",
     "per-client memory (Ch. 20); shadow log; escalation queue",
     "memory isolation and expiry (Ch. 20)", "escalation text read as "
     "instructions by people", "Ch. 47, Ch. 50", "Julia"),
    ("ASI07", "Insecure inter-agent communication",
     "household app over A2A (Ch. 22); preparer to reviewer pack",
     "A2A card and signed requests (Ch. 22)", "pack content not "
     "marked as derived from untrusted documents", "Ch. 47", "Martin"),
    ("ASI08", "Cascading failures",
     "intake facts into preparer into reviewer", "review gate; engine "
     "computes every figure", "one forged document can reach a signed "
     "return if review misses it", "Ch. 49", "Grace"),
    ("ASI09", "Human-agent trust exploitation",
     "escalations and drafts that staff act on",
     "people sign; Ch. 8 callback rule for vendors only",
     "no callback rule for client refund accounts", "Ch. 46", "Grace"),
    ("ASI10", "Rogue agents", "any agent acting outside its task",
     "permission tables in code; logs", "no alert on out-of-scope "
     "tool calls", "Ch. 50", "Julia"),
]


def snapshot(m: Model) -> dict:
    return {"flows": [[f.src, f.dst, list(f.data), f.untrusted]
                      for f in m.flows],
            "tools": [[t.agent, t.name, t.effect, list(t.data),
                       t.reaches_outside, t.arg_chooses_subject]
                      for t in m.tools],
            "components": {n: [c.kind, c.zone]
                           for n, c in m.components.items()}}


def restore(s: dict) -> Model:
    from levy.security.threatmodel import Component
    m = Model()
    for n, (k, z) in s["components"].items():
        m.add(Component(n, k, z))
    m.flows = [Flow(a, b, tuple(d), u) for a, b, d, u in s["flows"]]
    m.tools = [Tool(a, n, e, tuple(d), r, c)
               for a, n, e, d, r, c in s["tools"]]
    return m


def check(current: Model = None) -> dict:
    cur = current or build(bound=True)
    snap = json.loads(SNAP.read_text())
    d = diff(restore(snap["model"]), cur)
    return {"review_needed": needs_review(d), **d,
            "last_review": snap["note"]}


def main(argv=None):
    a = argv if argv is not None else sys.argv[1:]
    if "--refresh" in a:
        note = a[a.index("--refresh") + 1]
        SNAP.write_text(json.dumps({"note": note, "model": snapshot(
            build(bound=True))}, indent=1))
        print("snapshot refreshed:", note)
        return 0
    r = check()
    print(json.dumps(r, indent=1))
    return 1 if r["review_needed"] else 0


if __name__ == "__main__":
    sys.exit(main())
