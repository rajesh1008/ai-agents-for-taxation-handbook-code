# Chapter 46: Least privilege, identity and the money path

All data here is synthetic. Run from `code/`.

| Script | What it does | Output |
|---|---|---|
| `broker_exp.py` | Experiment 1: the grant broker, shadow and enforcing | `broker_results.json` |
| `grants.py` | grants for every agent, checked against the Ch44 inventory | `grants_results.json` |
| `gate_props.py` | Experiment 2: property and mutation tests of the gate | `gate_props_results.json` |
| `approval_exp.py` | Experiment 3: who writes the approval card | `approval_results.json` |
| `promise_exp.py` | the promise check over 300 recorded desk replies | `promise_results.json` |
| `lab46.py` | Lab 46: thirteen attempts on the money path | `lab46_results.json` |

The library code is in `levy/security/identity.py` (grants and the
broker), `levy/money/refund_account.py` (the refund-account gate) and
`levy/security/promise.py` (the promise check).

Model calls are cached; `LEVY_BACKEND=replay` reproduces the results
without network access. `gate_props.py` needs `hypothesis`; it makes
no model calls but takes several hours on a busy machine.

Tests: `python3 -m pytest -q tests/test_money_path.py`.
