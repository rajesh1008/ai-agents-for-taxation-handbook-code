# Chapter 43: online evaluation, shadow mode and the season pilot

A rehearsal stream of 120 client questions in clients' voices (all
synthetic), the released desk run over it in shadow, a comparator with
an outcome for every draft, a hand review of what the checks can't
see, the pilot's rules and the peeking problem, the intake agent's
online sample sizes, and a post-mortem loop with a held-out batch.
Desk runs use Chapter 38's desk (prompt v2 and the handoff guard) on
grok-4.3 and grok-4.20 at temperature 0.7. Every response is cached;
`LEVY_BACKEND=replay` forbids network calls.

| File | What it does |
| --- | --- |
| `stream.py` | 120 intents with engine gold, rewritten in six styles; `faithful()` |
| `checks43.py` | `score()`: checks by kind, X and new-fact rules, outcomes; repaired checks |
| `shadow.py` | released desk x2 (grok-4.3), grok-4.20 x1 over the stream |
| `review43.py` | hand labels on all 75 E and X drafts |
| `analysis43.py` | offline vs online, intervals, McNemar, by kind/style, batches |
| `pilot.py` | peeking simulation and control limits |
| `intake_shadow.py` | field vs household agreement (Ch41 v2); households needed online |
| `postmortem.py` | prompts v3 and v4: regression gate, stream, held-out batch |
| `lab43.py` | Lab 43: `tool_fit` |
| `sources/` | verified references |

    python3 -m chapters.ch43_online_eval.stream
    python3 -m chapters.ch43_online_eval.shadow
    python3 -m chapters.ch43_online_eval.analysis43
    python3 -m chapters.ch43_online_eval.pilot
    python3 -m chapters.ch43_online_eval.intake_shadow
    python3 -m chapters.ch43_online_eval.postmortem
    LEVY_BACKEND=replay python3 -m chapters.ch43_online_eval.lab43
    python3 -m pytest -q tests/test_online_eval.py

Headline results: released desk 97.3% offline (Ch42) and 101/120,
96/120 on the stream (pooled 82.1%, 75.4% to 88.3%); restyled plain
intents 189/196, X questions 2/20, new facts 6/24. grok-4.20 106/120 on
the checks, 97/120 after hand review (10 of 25 E/X drafts stated rules
from memory, 4 wrong; grok-4.3 0 of 50). Checks repaired: direction
("owes", "owed", "owing"; 11 right answers had failed) and zero
("$0"); neither changed a Ch42 result. "stay" is Ch42's repair. Peeking at
the ceiling: 6.4% weekly vs 2.0% once; 1.7% at two looks. Intake fields
87.5-98.2%, households 42/56. v3: offline 138/150, T2 FAIL; v4: 141/150,
HOLD; held-out 35 (v2), 55 (v3), 54 (v4) of 60. Desk calls this
chapter: 1,380 conversations, 2,709,660 input and 70,314 output tokens.
