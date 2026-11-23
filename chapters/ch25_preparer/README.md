# Chapter 25 — The return-preparation agent

## Run

```bash
cd code
python -m chapters.ch25_preparer.ashgrove51_exp   # who should do the arithmetic
python -m chapters.ch25_preparer.carters2026       # TY2026 household engine
python -m chapters.ch25_preparer.walkthrough       # pipeline + readiness gate + XML
python -m chapters.ch25_preparer.explain_exp       # xAI line explanations, checked
pytest tests/test_prepare.py -q
```

## Modules

| Path | Role |
|---|---|
| `levy/prepare/engine2026.py` | TY2026 Form 1040 household engine (SALT 40,400/505k, 2441 table, charity 0.5% floor, no 5695) |
| `levy/prepare/pipeline.py` | facts → readiness → engine → explain → state → export |
| `levy/prepare/explain.py` | template + `check_explanation` (figures + citation allow-list) |
| `levy/prepare/export_xml.py` | Levy-shaped XML (MeF schemas are SOR-only) |
| `levy/prepare/state.py` | Indiana IT-40; Hamilton 1.10% from DN #1 Eff. Oct 1, 2026; reciprocity KY/MI/OH/PA/WI |
| `chapters/ch25_preparer/carters2026.py` | James & Emily Carter TY2026 fixture |
| `ashgrove51_exp.py` | five conditions (v0 JSON, documents, fact sheet, extract+engine, code) |
| `explain_exp.py` | template vs model explanations |

## Key results

- Ashgrove-51: model_extracts+engine and code **100%** strict; model_factsheet 2% strict / 76.7% line-level; documents and v0_json 0% strict.
- Carters 2026: AGI **353,183**; itemized **40,624**; tax **59,785**; owe federal **12,200**; Indiana owe **698** (Schedule 2 homeowner deduction 2,500; Brightline withheld no county tax).
- Explain: template **0** issues / 8; model **8/8** clean after citation split and normalised IGNORE (cached xAI).
