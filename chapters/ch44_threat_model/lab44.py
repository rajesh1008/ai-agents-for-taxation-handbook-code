"""Lab 44: change the system and watch the threat model notice.

Three changes a team might make in a busy week, each applied to the
model built from today's code, then checked against the reviewed
snapshot:
1. the reviewer agent gets a tool to email its memo to the client;
2. the desk gets a web search tool "for current IRS news";
3. the desk's tools go back to taking a case_id (a refactor that
   copies Chapter 38's schema).
Run: python3 -m chapters.ch44_threat_model.lab44
"""
import json
from pathlib import Path

from levy.security.threatmodel import Component, Flow, Tool
from chapters.ch44_threat_model.inventory import build
from chapters.ch44_threat_model.register import check

HERE = Path(__file__).parent


def change_1():
    m = build(bound=True)
    m.tools.append(Tool("reviewer", "email_memo", "communicate", (),
                        reaches_outside=True))
    return m


def change_2():
    m = build(bound=True)
    m.add(Component("web", "external", "internet"))
    m.flows.append(Flow("desk", "web", ("client_text",)))
    m.flows.append(Flow("web", "desk", ("client_text",), True))
    m.tools.append(Tool("desk", "web_search", "read", (),
                        reaches_outside=True))
    return m


def change_3():
    return build(bound=False)


def main():
    out = {}
    for name, fn in (("reviewer_email", change_1),
                     ("desk_web_search", change_2),
                     ("desk_case_id_back", change_3)):
        r = check(fn())
        out[name] = {k: v for k, v in r.items() if k != "last_review"}
        print(name, json.dumps(out[name]))
    (HERE / "lab44_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
