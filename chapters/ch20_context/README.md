# Chapter 20: Context engineering for tax agents

Code for `levy.context`: sections with trust, tax year and source; packets in a
fixed order with a stable prefix and a packet log (`packet.py`); a budgeter that
fails loudly and names what it drops (`budget.py`); the numbered rulebook
(`rulebook.py`); per-client memory with provenance and expiry (`memory.py`); a
freshness check (`freshness.py`); spotlighting and a phrase scanner
(`defensive.py`); and model-free rule checks for drafts (`checks.py`).

| Script | What it does | Output |
|---|---|---|
| `carters_packet.py` | Assembles the Carters' 2026 packet at four budgets | `carters_packet.json`, `.txt`, `_log.json` |
| `carters_draft.py` | One model call on the packet, then the R1/R3/R4 checks | `carters_draft.json` |
| `leakage.py` | Shared similarity memory vs `ClientMemory` (no model) | `leakage_results.json` (8/10 vs 0/10 packets leak) |
| `experiments.py position position_long` | Decisive fact at start/middle/end, ~450 and ~12,360 tokens | `position_results.json`, `position_long_results.json` |
| `experiments.py injection` | 10 planted documents x none/delimit/datamark | `injection_results.json` (obeyed 3/2/1 of 10) |
| `experiments.py caching` | Live prefix-cache measurement at xAI | `caching_results.json`, `caching_results_noheader.json` |

Model: xAI `grok-4.20-0309-non-reasoning`, temperature 0 (`LEVY_BACKEND=xai`,
key from `XAI_API_KEY` or `~/.secrets/xai.env`; never commit it). Position and
injection responses are cached under `evals/cache`; the caching test is live by
design. All documents and clients are synthetic.

Tests: `pytest tests/test_context.py`.
