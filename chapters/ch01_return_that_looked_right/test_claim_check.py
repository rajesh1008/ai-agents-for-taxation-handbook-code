from datetime import date
from chapters.ch01_return_that_looked_right.claim_check import (
    Child, age_at_year_end, expected_child_credits, check)


def test_age_17_in_november_is_not_ctc_child():
    assert age_at_year_end(date(2008, 11, 3)) == 17
    assert expected_child_credits([Child("N", date(2008, 11, 3))]) == 500


def test_born_jan_1_2009_is_16_at_year_end():
    assert age_at_year_end(date(2009, 1, 1)) == 16


def test_carter_draft_has_three_errors():
    kids = [Child("N", date(2008, 11, 3)), Child("L", date(2013, 4, 19)),
            Child("S", date(2018, 8, 30))]
    d = {"itemizes": True, "child_credits": 6000,
         "itemized": {"employee_home_office": 6140, "mortgage_interest": 14210,
                      "state_local_taxes": 9870, "charity": 2300}}
    items = {f.item for f in check(d, kids, "mfj", True)}
    assert items == {"employee_home_office", "child_credits", "itemizing"}
