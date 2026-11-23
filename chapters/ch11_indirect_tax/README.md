# Chapter 11: Indirect tax (sales tax, VAT and GST)

| File | What it does |
|---|---|
| `lakeview_counter.py` | A basket at Lakeview's counter under Indiana's (SST) food and prepared-food definitions, 7% |
| `northbridge_nexus.py` | Economic nexus for Northbridge across ten states (two refused), and five resale certificates tested |
| `northbridge_vat.py` | Northbridge GmbH supplies under EU place-of-supply rules (one refused), and the UK branch's nine-box VAT return |
| `india_gst.py` | Northbridge India: CGST/SGST vs IGST, IRN and e-way bill tests, GSTR-2B reconciliation, Rule 88A set-off |
| `ask_indirect.py` | A model on twelve determinations, scored against the engines (`--backend replay` offline) |

Library code: `levy/indirect/salestax.py`, `vat.py`, `gst.py`, `bas.py`.

```bash
python -m chapters.ch11_indirect_tax.northbridge_nexus
python -m chapters.ch11_indirect_tax.india_gst
pytest tests/test_indirect.py -q
```

Rates and thresholds are dated in each module (checked 15 Nov 2026 IST). States, member states and categories that are not modelled raise `OutOfScope`. All data and GSTINs are synthetic. Not tax advice.
