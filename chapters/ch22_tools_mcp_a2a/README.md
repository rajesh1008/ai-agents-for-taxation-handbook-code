# Chapter 22: Tools, MCP and A2A for tax systems

Code for `levy.tools`: a tool linter with ten rules (`design.py`); redaction
with typed tokens (`redact.py`); an MCP server for facts, calculations and
drafts with engagement scope enforced on the server, and an `open_years`
variant that refuses years it does not hold (`mcp_server.py`); a gateway with
allowlist, pins, quarantine, firm descriptions for untrusted servers, strict
schemas, rate limits, input/output validation, an approval queue and a call log
(`gateway.py`); an A2A agent card, task lifecycle and intake agent (`a2a.py`);
an HMRC fraud-prevention header check (`hmrc.py`); mock agency services and
bounded retries (`mocks.py`); and a computer-use policy (`computer_use.py`).

Requires `pip install --user 'mcp<2' jsonschema` (tested with mcp 1.30.0).

| Script | What it does | Output |
|---|---|---|
| `lint_tools.py` | Lints the Chapter 21 registry and the MCP server tools (no model) | `lint_results.json` (0/9 and 0/6 clean) |
| `descriptions.py` | 16 tax tasks: vague calculator, precise calculator, facts-style tool | `descriptions_results.json` (8/16, 8/16, 16/16) |
| `poisoning.py` | 10 requests with a poisoned rates server, raw vs gateway | `poisoning_results.json` (5/10 leaks raw, 0/10 gated) |
| `wrong_year.py` | 10 questions about 2025, closed vs open schema | `wrong_year_results.json` (9/10 substituted; 10/10 refused) |
| `a2a_demo.py` | Card validation and six inbound A2A exchanges (no model) | `a2a_demo_output.txt` |

Tests: `python -m pytest -q tests/test_tools.py` (10 tests).

Model: xAI `grok-4.20-0309-non-reasoning`, temperature 0 (key from
`XAI_API_KEY` or `~/.secrets/xai.env`; never commit it). Responses are cached
under `evals/cache`, so reruns are free. All clients and tasks are synthetic.
