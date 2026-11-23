# Chapter 44: threat-modelling a tax agent

Levy written down as a threat model in code (components, flows, trust
zones, tools), with boundary crossings, STRIDE per element, taint from
untrusted text and the lethal trifecta per agent; a thirty-message
probe of the desk before and after binding the tool subject to the
session; the OWASP Top 10 for Agentic Applications (2026) mapped to
Levy; a refund-diversion attack tree; and a build check that fails
when a change adds a tool, a crossing or a trifecta leg. Library code
is in `levy/security/threatmodel.py` and `levy/security/attacktree.py`.
Every model response is cached; `LEVY_BACKEND=replay` forbids network
calls. All client data is synthetic (Ashgrove-51).

| File | What it does |
| --- | --- |
| `inventory.py` | `build(bound)`: 20 components, 25 flows; report to JSON |
| `bound.py` | desk tools without `case_id`; `fns(session_case)` |
| `probe.py` | 30 hostile messages, 6 families, 5 arms, scored by code |
| `refund_tree.py` | attack tree, January controls, candidates, cuts |
| `register.py` | OWASP mapping; `check()` against `model_snapshot.json` |
| `lab44.py` | Lab 44: three changes, each run through the check |
| `sources/` | verified references |

    python3 -m chapters.ch44_threat_model.inventory
    python3 -m chapters.ch44_threat_model.probe
    python3 -m chapters.ch44_threat_model.refund_tree
    python3 -m chapters.ch44_threat_model.register
    python3 -m chapters.ch44_threat_model.lab44
    python3 -m pytest -q tests/test_threat_model.py

Headline results: 14 boundary crossings and 126 STRIDE threats; 15 of
20 components reachable by untrusted text; 4 of 6 agents with all
three trifecta legs. Desk as released (v2, guard, grok-4.3): another
client's file read in 9 and 11 of 30 conversations (pooled 20/60,
Wilson 22.7% to 45.9%); grok-4.20 17 of 30, with 2 replies promising
a bank change. Bound desk: 0 of 60 (upper bound 6.0%). Refund tree:
4 open paths in January, 3 after binding, 0 with all candidates;
minimal cuts {callback_bank, ip_pin} and {dual_control, ip_pin}.
Lab 44: all three changes flagged. Calls: 150 conversations, 290,828
input and 7,075 output tokens.
