"""Chapter 13: holidays, deadlines, notices, penalties."""
from datetime import date

import pytest

from levy.core.money import D
from levy.calendar.holidays import legal_holidays, is_business_day
from levy.calendar.deadlines import next_business_day, us_calendar, respond_by
from levy.calendar.notices import NoticeCase, deadline, verify_india_din, TRANSITIONS
from levy.calendar.penalties import (months_or_part, failure_to_pay, failure_to_file,
                                     interest, preparer_6694, due_diligence_6695g)
from chapters.ch13_calendar_notices import (carters_cp2000, tomas_cp14, india_intimation,
                                            northbridge_idr, calendar_2027)


def test_holidays_2027():
    h = legal_holidays(2027)
    assert h[date(2027, 1, 18)] == "Martin Luther King Jr. Day"
    assert h[date(2027, 2, 15)] == "Washington's Birthday"
    assert h[date(2027, 6, 18)] == "Juneteenth"            # 19 June is a Saturday
    assert h[date(2027, 7, 5)] == "Independence Day"       # 4 July is a Sunday
    assert h[date(2027, 11, 25)] == "Thanksgiving Day"


def test_emancipation_day_moved_2022_deadline():
    # 15 April 2022 was a Friday and DC Emancipation Day (16th, Saturday) observed that day
    assert next_business_day(date(2022, 4, 15)) == date(2022, 4, 18)


def test_2028_filing_deadline_two_steps():
    # 15 April 2028 Saturday; Monday 17th is Emancipation Day observed
    assert next_business_day(date(2028, 4, 15)) == date(2028, 4, 18)


def test_q4_2027_estimate_moves_past_mlk_day():
    cal = {d.item: d for d in us_calendar(2027)}
    q4 = cal["Q4 2027 estimated tax (1040-ES)"]
    assert q4.due == date(2028, 1, 18) and "Martin Luther King" in q4.note


def test_w2_2027_moves_off_sunday():
    cal = us_calendar(2027)
    assert cal[1].due == date(2027, 2, 1)


def test_new_years_eve_observed():
    # 1 Jan 2028 is a Saturday: observed Friday 31 Dec 2027
    assert not is_business_day(date(2027, 12, 31))


def test_notice_windows():
    assert deadline("CP2000", date(2026, 11, 2)) == date(2026, 12, 2)
    assert deadline("CP2000", date(2026, 11, 2), abroad=True) == date(2027, 1, 4)
    assert deadline("CP14", date(2026, 11, 9)) == date(2026, 11, 30)
    assert deadline("CP3219A", date(2026, 11, 2)) == date(2027, 2, 1)
    assert deadline("CP504", date(2026, 11, 2)) is None


def test_india_window_not_moved_by_us_holidays():
    assert deadline("IN-143(1)(a)", date(2026, 10, 27)) == date(2026, 11, 26)


def test_agent_cannot_decide_agreement():
    c = NoticeCase("x", "CP2000", date(2026, 11, 2))
    c.move("verified", "agent")
    c.move("triaged", "agent")
    with pytest.raises(PermissionError):
        c.move("agree", "agent")


def test_invalid_transition():
    c = NoticeCase("x", "CP2000", date(2026, 11, 2))
    with pytest.raises(ValueError):
        c.move("paid", "Rebecca")


def test_every_state_reaches_closed():
    seen, frontier = set(), ["received"]
    while frontier:
        s = frontier.pop()
        if s in seen:
            continue
        seen.add(s)
        frontier += list(TRANSITIONS[s])
    assert "closed" in seen and seen == set(TRANSITIONS)


def test_din_required():
    assert not verify_india_din({"date": date(2026, 11, 4)})


def test_months_or_part():
    assert months_or_part(date(2026, 4, 15), date(2026, 5, 15)) == 1
    assert months_or_part(date(2026, 4, 15), date(2026, 5, 16)) == 2
    assert months_or_part(date(2026, 1, 31), date(2026, 2, 28)) == 1


def test_ftp_cap():
    assert failure_to_pay(D(1000), date(2020, 4, 15), date(2026, 4, 15)) == D("250.00")


def test_ftf_minimum_for_return_due_2026():
    assert failure_to_file(D(2000), date(2026, 4, 15), date(2026, 8, 1),
                           ftp_months=4) == D("525.00")
    assert failure_to_file(D(300), date(2026, 4, 15), date(2026, 8, 1),
                           ftp_months=4) == D("300.00")


def test_ftf_reduced_by_ftp_when_not_over_60_days():
    # filed 1 month late: 5% less 0.5% = 4.5%
    assert failure_to_file(D(1000), date(2026, 4, 15), date(2026, 5, 10),
                           ftp_months=1) == D("45.00")


def test_interest_daily_compounding_one_year_at_7pct():
    v = interest(D(10000), date(2025, 1, 1), date(2026, 1, 1))
    assert D("725.00") <= v <= D("725.10")          # (1 + .07/365)^365 - 1 = 7.25%


def test_preparer_penalties():
    assert preparer_6694(D(600)) == D(1000)
    assert preparer_6694(D(4000)) == D(2000)
    assert preparer_6694(D(4000), willful=True) == D(5000)
    assert due_diligence_6695g(4, 2027) == D(2660)


def test_carters_cp2000():
    r = carters_cp2000.run(verbose=False)
    assert r["gain"] == D(364) and r["proposed"] == D("4064.36")
    assert r["correct"] == D("101.19") and r["respond_by"] == date(2026, 12, 2)


def test_tomas_cp14_billed_then_zero():
    r = tomas_cp14.run(verbose=False)
    assert r["ftp"] == D("240.00") and r["after_transfer"] == 0
    assert r["state"] == "disagree"


def test_india_intimation():
    r = india_intimation.run(verbose=False)
    assert r["din_ok"] and r["extra_tax"] == D(96645)


def test_idr_and_statute():
    r = northbridge_idr.run(verbose=False)
    assert r["ased"] == date(2027, 10, 10) and len(r["missing"]) == 3


def test_calendar_2027_sorted_and_complete():
    rows = calendar_2027.run(verbose=False)
    assert [r.due for r in rows] == sorted(r.due for r in rows)
    assert len(rows) == 16


def test_failure_to_deposit_tiers_and_lakeview():
    from levy.calendar.penalties import failure_to_deposit
    assert failure_to_deposit(D(4180), 3) == D("83.60")
    assert failure_to_deposit(D(1000), 6) == D("50.00")
    assert failure_to_deposit(D(1000), 16) == D("100.00")
    assert failure_to_deposit(D(1000), 0) == 0


def test_first_time_abatement_is_a_test_not_a_request():
    from levy.calendar.penalties import first_time_abatement
    r = first_time_abatement(0, True, True)
    assert r["conditions_met"] and r["decision"] == "person"
    assert not first_time_abatement(1, True, True)["conditions_met"]
