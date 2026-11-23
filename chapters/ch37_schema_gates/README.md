# Chapter 37: Structured outputs and schema gates

All model calls: grok-4.20-0309-non-reasoning (xAI), cached under `evals/cache`.

| Script | What it does | Headline |
|---|---|---|
| `intake_exp.py` | 24 intake notes x prompt / strict / strict_req | invented facts 1 / 1 / 8; strict_req wrote 000-00-0000 six times |
| `gate_exp.py` | Exp 2 (HOUSEHOLD_V2 + gate) and Exp 3 (naive vs routed repair) | v2: 15 PASS, 9 ASK, 0 invented; naive repair deleted facts in 4 records |
| `order_exp.py` | Ch35 arithmetic under strict schemas, key order swapped | tax first 0/48, working first 32/48 |
| `irn_exp.py` + `invoices.py` | 7 GST e-invoices x prompt / strict / facts+engine | published schema 0 errors; facts arm 7/7 totals right |
| `lab37.py` | 9 real failures through Levy's gate and 3 weaker gates | Levy 9/9 expected; fail-open passes 4 |

Library code: `levy/schema/` (artefacts, rules, gst_irn, gate). Tests:
`tests/test_schema_gates.py`. Sources (IRS, NIC/CBIC, xAI, HMRC, Peppol)
are in `sources/` with URLs and fetch dates. Every SSN is a Publication
1436 test number; every GSTIN is invented.

    cd code
    python -m chapters.ch37_schema_gates.lab37
