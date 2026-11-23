# Chapter 13: The calendar, notices, audits and professional duty

| File | What it does |
|---|---|
| `calendar_2027.py` | The 2027 US calendar with dates moved under IRC 7503 (weekends, federal holidays, DC Emancipation Day) and India's first year under the 2025 Act |
| `carters_cp2000.py` | The Carters' CP2000 for 2024: zero-basis RSU sale, proposed vs correct tax, interest, response date, notice case |
| `tomas_cp14.py` | Tomás Reyes's CP14: a misapplied extension payment; penalty and interest billed, then transferred to zero |
| `india_intimation.py` | Northbridge India's s.143(1)(a) proposed adjustment (late employee PF deposits), DIN check |
| `northbridge_idr.py` | Northbridge's LB&I examination: IDR tracking and the assessment statute date |
| `ask_calendar.py` | A model on ten dates and amounts, scored against the engine (`--backend replay` offline) |

Library code: `levy/calendar/holidays.py`, `deadlines.py`, `notices.py`, `penalties.py`.

```bash
python -m chapters.ch13_calendar_notices.calendar_2027
python -m chapters.ch13_calendar_notices.carters_cp2000
pytest tests/test_calendar.py -q
```

Interest rates, penalty floors and due-diligence amounts are dated tables (checked 15 Nov
2026 IST). Statewide holidays and IRS disaster postponements are inputs, not modelled.
Notice cases reserve every decision (agree, respond, pay) for a person. All client data are
synthetic. Not tax advice.
