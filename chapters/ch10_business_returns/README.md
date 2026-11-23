# Chapter 10: Business entities and their returns

| File | What it does |
|---|---|
| `casa_reyes_2025.py` | Casa Reyes Taqueria LLC's 2025 Schedule C, Schedule SE, the home-office figure it would get if it qualified (it does not), SEP and solo 401(k) room |
| `entity_choice.py` | Sole proprietor vs S corporation vs C corporation for Tomás and Lucía Reyes at three profit levels, every assumption printed |
| `lakeview_k1.py` | Lakeview's Schedule K to Maya's K-1, stock basis in the Reg. 1.1367-1(f) order, her simplified 1040, and a per-share-per-day what-if |
| `owners.py` | A two-member LLC (partnership) K-1 projection with a guaranteed payment; Tomás's 2026 estimated tax instalments |
| `ask_entities.py` | A model says which return ten entities file and when; scored against `levy.entities.forms` (`--backend replay` offline) |

Library code: `levy/entities/selfemp.py`, `qbi.py`, `k1.py`, `estimates.py`, `compare.py`, `forms.py`.

```bash
python -m chapters.ch10_business_returns.casa_reyes_2025
python -m chapters.ch10_business_returns.entity_choice
pytest tests/test_entities.py -q
```

Federal only unless stated. Parameters are dated in each module (checked 15 Nov 2026 IST). All data is synthetic. Not tax advice.
