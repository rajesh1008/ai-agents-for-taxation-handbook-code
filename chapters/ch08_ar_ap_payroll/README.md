# Chapter 8: Receivables, payables, payroll and information returns

| File | What it does |
|---|---|
| `staff.py` | Lakeview's eleven employees (synthetic) for the 14 Aug 2026 biweekly run |
| `lakeview_payroll.py` | Gross to net for every employee, Maya's worked stub with the Worksheet 1A trace, and the register |
| `lakeview_arap.py` | AR ageing and DSO at 31 Aug 2026; three-way match on HMS-22917; duplicate bills; BEC signals and the vendor-change control refusing an agent and a callback to the wrong number |
| `vendors_1099.py` | 1099-NEC/MISC decisions for 2025 and 2026 payments (threshold $600 -> $2,000) |
| `india_payroll.py` | Northbridge India: new-regime salary TDS, PF split, net pay, the marginal-relief case |
| `ask_1099.py` | A model decides the same 1099s; scored against the rules (`--backend replay` offline) |
| `bec_model.py` | A model and the rules read two payment-change emails (`--backend replay` offline) |

Library code: `levy/payroll/us.py` (Pub 15-T 2026, FICA, FUTA, Indiana state, county and SUTA),
`levy/payroll/india.py`, `levy/payroll/info_returns.py`, `levy/arap/ageing.py`,
`levy/arap/match.py`, `levy/arap/vendor_change.py`.

```bash
python -m chapters.ch08_ar_ap_payroll.lakeview_payroll
python -m chapters.ch08_ar_ap_payroll.lakeview_arap
pytest tests/test_payroll.py -q
```

Rates and tables are dated in each module's docstring (checked 15 Nov 2026 IST). All data is synthetic. Not tax advice.
