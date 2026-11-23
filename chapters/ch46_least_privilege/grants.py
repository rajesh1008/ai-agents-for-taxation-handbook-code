"""Task grants for every Levy agent (Chapter 46).

Each task names the agent, the tools the task needs, who delegates it
and how long it lives. check() compares the table with Chapter 44's
inventory: every agent tool must belong to some task, no task may
include a tool its agent doesn't have, and tools that carry bank data
get the short lifetime.
Run: python3 -m chapters.ch46_least_privilege.grants
"""
import json
from pathlib import Path

from chapters.ch44_threat_model.inventory import build

HERE = Path(__file__).parent
MIN = 60

TASKS = {
    "answer client question": ("desk", {"get_return", "what_if",
                                        "explain", "escalate", "reply"},
                               "session", 15 * MIN),
    "chase missing documents": ("intake", {"send_question",
                                           "record_answer"},
                                "staff", 24 * 60 * MIN),
    "extract documents": ("preparer", {"extract"}, "staff", 30 * MIN),
    "draft return": ("preparer", {"compute", "build_xml"}, "staff",
                     30 * MIN),
    "review return": ("reviewer", {"read_pack", "draft_memo"}, "staff",
                      60 * MIN),
    # First version: 60 minutes. check() flagged it, since bank
    # feeds are bank data; now 30.
    "categorise transactions": ("bookkeeping", {"read_feeds", "label"},
                                "staff", 30 * MIN),
    "ask client about a transaction": ("bookkeeping", {"contact_client"},
                                       "staff", 60 * MIN),
    "route a vendor bank change": ("bookkeeping",
                                   {"route_vendor_change"}, "staff",
                                   15 * MIN),
    "draft notice response": ("notices", {"read_notice",
                                          "draft_response", "escalate"},
                              "staff", 60 * MIN),
}
SHORT = 30 * MIN     # tasks touching bank data live at most this long


def check():
    m = build(bound=True)
    have = {}
    for t in m.tools:
        have.setdefault(t.agent, {})[t.name] = t
    problems, covered = [], set()
    for task, (agent, tools, by, ttl) in TASKS.items():
        for name in tools:
            if name not in have.get(agent, {}):
                problems.append(f"{task}: {agent} has no tool {name}")
            else:
                covered.add((agent, name))
        bank = [n for n in tools if n in have.get(agent, {}) and
                "bank" in have[agent][n].data]
        if bank and ttl > SHORT:
            problems.append(f"{task}: bank data {bank} for {ttl}s")
    for agent, tools in have.items():
        for name in tools:
            if (agent, name) not in covered:
                problems.append(f"{agent}.{name} belongs to no task")
    rows = []
    for agent, tools in sorted(have.items()):
        tasks = [k for k, v in TASKS.items() if v[0] == agent]
        biggest = max(len(TASKS[k][1]) for k in tasks)
        rows.append({"agent": agent, "standing_tools": len(tools),
                     "tasks": len(tasks), "largest_task_tools": biggest})
    return problems, rows


if __name__ == "__main__":
    p, rows = check()
    print("problems:", p)
    for r in rows:
        print(r)
    (HERE / "grants_results.json").write_text(json.dumps(
        {"problems": p, "agents": rows}, indent=1))
