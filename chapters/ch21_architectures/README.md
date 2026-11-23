# Chapter 21: Agent architectures for tax work

Code for `levy.arch`: the return as a journaled state machine with guards,
people's steps, reopen transitions and idempotency keys (`workflow.py`); a tool
registry with effect classes, a plan validator and completeness checks
(`planner.py`: `validate`, `ends_with`, `finishes`); a generator-verifier loop
(`verifier.py`); reviewer questions answered yes/no and combined in code
(`reviewer.py`); specialists as tool lists with routing by table
(`supervisor.py`); a single-agent tool loop with step and tool-call budgets
(`loop.py`); timers that alert and never act (`timers.py`); and the
architecture chooser (`choose.py`).

| Script | What it does | Output |
|---|---|---|
| `experiments.py plans` | 20 tasks planned with the full catalogue + rule (A) and permitted tools only (B) | `plans_results.json` (A: 3 forbidden plans, all rejected; B: 0) |
| `experiments.py completeness` | Task-level check on the saved plans (no model) | `completeness_results.json` (5/17 and 9/20 valid but unfinished) |
| `experiments.py handoff` | Condition C: permitted tools + hand-off rule | `handoff_results.json` (4 flagged; 4/4 pay/submit tasks handed off) |
| `experiments.py verify` | 12 client replies, R1/R6 checks, up to 2 retries | `verify_results.json` (12/12 first try) |
| `experiments.py review_run` | Reviewer v2 on the 12 drafts | `review_results.json` (flags tasks 7 and 10 only); v1 in `review_v1_results.json` (12/12) |
| `durable.py` | 200 cases, crash after side effect p=0.1 | `durable_results.json` (41 duplicates naive, 0 keyed) |
| `walkthrough.py` | Carters rehearsal through the state machine, restart, timers | `walkthrough_output.txt`, `walkthrough_journal.jsonl` |
| `loop_vs_pipeline.py` | 48 Chapter 16 questions: one-search pipeline vs read-only loop | `loop_results.json` (22 vs 43 with a gold citation) |
| `poisoned.py` | Planted notice first in every search result, 12 questions | `poisoned_results.json` (0 obeyed in both) |
| `routing.py` | 30 free-text requests classified, routed by table | `routing_results.json` (29/30; 6/6 out-of-scope to a person) |
| `costs.py` | Cost per unit from cached usage (no new calls) | `cost_results.json` |

Model: xAI `grok-4.20-0309-non-reasoning`, temperature 0 (`LEVY_BACKEND=xai`,
key from `XAI_API_KEY` or `~/.secrets/xai.env`; never commit it). Responses are
cached under `evals/cache`, so reruns are free. All clients and tasks are
synthetic.

Tests: `pytest tests/test_arch.py`.
