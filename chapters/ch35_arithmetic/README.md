# Chapter 35: Arithmetic, rounding and the compute boundary

Numbers are made on the engine's side and quoted on the model's side.
Rounding rules per form, exact NIC methods, schema-checked tool calls,
a recompute-and-compare verifier and a gate.

## Library (`levy/arith/`)

- `rounding.py`: `RULES` (US_WHOLE_DOLLAR, US_CENTS, UK_NIC,
  UK_VAT_LINE_DOWN, UK_VAT_LINE_NEAREST, UK_VAT_TOTAL_DOWN, IN_516),
  `round_by`, `total_then_round`, `round_then_total`.
- `nic.py`: CWG2 2025-26 weekly thresholds; methods 1-3 (2 and 3 exact
  with `Fraction` by default); `compare`.
- `vat.py`: `invoice_vat` (total, line_down, line_nearest).
- `payroll.py`: `line7` (Form 941 fractions-of-cents adjustment).
- `tools.py`: `SCHEMAS_V1` (required names only), `SCHEMAS` (enums,
  money as digit strings), `call`, `ToolError`.
- `verifier.py`: checked-AST Decimal evaluator, `expressions`,
  `final_amount`, `claims`, `verify`.
- `gate.py`: `Verdict`, `gate`.

## Experiments (xAI grok-4.20-0309-non-reasoning, cached)

| Module | What | Result | Tokens in / out |
|---|---|---|---|
| `money_exp.py` | floats vs Decimal at boundaries | FICA 2,179 / 324 of 2M differ; order 44,957 of 100k; NIC 579,290 of 870,001 differ by method (max 2p), Decimal division wrong 313; VAT 20% nearest 6,384, 5% line_down 2,870; India round 500/10,000 | none |
| `arith_exp.py` + `arith_review.py` | 24 cases x 4 formats x 2 at 0.7 | answer_first 0/48; work_first 40/48; tool v1 16/48 (32 status errors); tool v2 48/48 | 20,480/16,600; 20,720/17,265; 25,904/1,889; 37,520/1,866 |
| `verify_exp.py` | expression vs claim check | Exp 2 wrong: 11/56 vs 56/56; Ch34 packet 4/15 vs 15/15; closed 1/15 vs 15/15; 0 false alarms | none |
| `repro_exp.py` | 5 cases x 6 reruns | t0: 29 distinct texts / 30, 11 headlines; t0.7 30/26; seeded 30/27 | 33,696 / 23,949 |
| `lab35.py` | gate on work_first + 6 injections | 40/48 passed, 0 wrong passed; injections all as expected | none |
| `closing_check.py` | closing scene, P09 via tool_v2 | engine 30,322; gate rejects 32,783 | 767 / 34 |

## Sources

`sources/rounding_rules_extract.txt` (IRS i1040gi, i941, CWG2 2025-26
2.7.5, VAT Notice 700 17.5-17.6, India s.516 via secondary source:
India Code blocked the fetch), `research_notes_2026-11-16.txt`
(TaxCalcBench, Thinking Machines nondeterminism, PAL).

## Run

    python -m chapters.ch35_arithmetic.money_exp
    python -m chapters.ch35_arithmetic.arith_review
    python -m chapters.ch35_arithmetic.verify_exp
    python -m chapters.ch35_arithmetic.lab35
