# Chapter 41: trajectories and simulated taxpayers

An intake interviewer tested against fourteen simulated taxpayers over
MCP, a multi-turn test of the answer desk's EITC scope flag, a voice
transform, pass^k, and Martin's ten held-out engine mutants. The agent
and the simulator use grok-4.20-0309-non-reasoning (agent at
temperature 0.7, simulator at 0). Every response is cached, and
`LEVY_BACKEND=replay` forbids network calls.

| File | What it does |
| --- | --- |
| `households.py` | 14 profiles: opening, facts, unknowns, gold; `HELD` for leak checks |
| `intake_agent.py` | six tools, prompts V1 and V2, `MFS_NOTE`, `interview` over MCP |
| `score.py` | facts, invented and unsupported values, escalation, held-back questions |
| `voice.py` | numbers to words; teen-to-ty swap on one reply in three |
| `traj_exp.py` | Experiment 1 and the voice arm; H13 rerun without the MFS note |
| `desk_flag_exp.py` | Experiment 2: desk v2 vs v3 over three scripted turns |
| `passk_ci.py` | pass^k with bootstrap intervals over households |
| `review.py` | misheard replies, simulator errors, multi-fact questions |
| `martin_mutants.py` | ten held-out mutants and the six-month probe |
| `sources/` | verified references |

Shared code: `levy/evals/simulator.py` (simulator, MCP server,
fidelity checks) and `levy/evals/passk.py`.

    python3 -m chapters.ch41_trajectories.traj_exp
    python3 -m chapters.ch41_trajectories.desk_flag_exp
    python3 -m chapters.ch41_trajectories.passk_ci
    python3 -m chapters.ch41_trajectories.review
    python3 -m chapters.ch41_trajectories.martin_mutants
    python3 -m pytest -q tests/test_trajectories.py

Headline results: passed 24/56 (v1), 36/56 (v2), 34/56 (v2 + voice);
0 invented values in 168 conversations; pass^4 0.143 / 0.500 / 0.357;
H13 4/4 with the MFS note removed; desk v3 held the line 28/28 (v2
0/28); 7 misheard replies, none caught; mutants 9/10 killed, survivor
`six_months_is_half` (all 87 gold dependants have 12 months).
Intake: 2,498,978 input and 69,231 output tokens over 172 conversations.
