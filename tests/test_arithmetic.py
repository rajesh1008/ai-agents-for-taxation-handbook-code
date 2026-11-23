"""Chapter 35: rounding, NIC methods, VAT, tools, verifier, gate and
the pinned experiment results."""
import json
from decimal import Decimal
from pathlib import Path

import pytest

from levy.arith import tools
from levy.arith.gate import gate
from levy.arith.nic import compare, method_2
from levy.arith.rounding import (round_by, round_then_total,
                                 total_then_round)
from levy.arith.vat import invoice_vat
from levy.arith.verifier import expressions

from chapters.ch35_arithmetic import arith_review, lab35, verify_exp

HERE = Path(arith_review.__file__).resolve().parent


def test_official_rounding_examples():
    assert round_by("US_WHOLE_DOLLAR", "1.39") == 1
    assert round_by("US_WHOLE_DOLLAR", "2.50") == 3
    assert round_by("UK_NIC", "1.005") == Decimal("1.00")
    assert round_by("UK_NIC", "1.0051") == Decimal("1.01")
    assert round_by("UK_VAT_LINE_DOWN", "0.8676") == Decimal("0.867")
    assert round_by("UK_VAT_LINE_NEAREST", "0.8676") == Decimal("0.87")
    for x, want in (("252844.99", 252840), ("252845", 252850),
                    ("252846.01", 252850)):
        assert round_by("IN_516", x) == want


def test_python_round_is_not_the_rule():
    assert round(2.5) == 2 and round_by("US_WHOLE_DOLLAR", "2.5") == 3
    assert round(252845, -1) == 252840
    assert round_by("IN_516", 252845) == 252850


def test_rounding_order():
    items = ["1.40", "1.40", "1.40"]
    assert total_then_round(items) == 4 and round_then_total(items) == 3


def test_nic_methods_and_exact_division():
    r = compare("300.50", 3)
    assert r["method_2"][1] == Decimal("1.86")
    assert method_2("300.50", 3, exact=False)[1] == Decimal("1.89")
    assert compare("726.07", 3)["method_2"][1] == Decimal("65.70")
    assert compare("726.07", 3)["method_1"][1] == Decimal("65.71")


def test_vat_methods():
    lines = ["0.43"] * 10
    assert invoice_vat(lines, method="total") == Decimal("0.86")
    assert invoice_vat(lines, method="line_nearest") == Decimal("0.90")


def test_tax_table_example_from_instructions():
    assert tools.call("tax_from_table", {"year": 2025, "status": "mfj",
                                         "taxable_income": "25300"}) == 2562


def test_tool_refuses_bad_arguments():
    for args in ({"year": 2027, "status": "married filing jointly",
                  "taxable_income": "1"},
                 {"status": "mfj", "taxable_income": "1"},
                 {"year": 2027, "status": "mfj", "taxable_income": 1.5},
                 {"year": 2030, "status": "mfj", "taxable_income": "1"}):
        with pytest.raises(tools.ToolError):
            tools.call("tax_from_table", args)
    assert tools.SCHEMAS["tax_from_table"]["properties"]["status"][
        "enum"] == ["single", "mfj", "mfs", "hoh"]


def test_verifier():
    assert expressions("5 x 3 = 16")
    assert not expressions("- 12% on the next $78,450 ($104,050 – "
                           "$25,600) = $9,414")
    assert expressions("Tax = 12% × ($104,050 − $25,600) = $9,500")
    assert not expressions("$1,280 + $4,707 + $4,818 = $10,805")
    assert expressions("10% of $12,800 = $1,290")


def test_gate():
    assert gate("TAX: $10,805", "10805").passed
    assert not gate("TAX: $10,813", "10805").passed
    assert not gate("about $10,800", "10805").passed


def test_money_experiment_pinned():
    d = json.loads((HERE / "money_results.json").read_text())
    assert d["fica"]["float_round_differs"] == 2179
    assert d["order"]["differ"] == 44957 and d["order"]["worst"] == "2"
    assert d["nic"]["decimal_division_wrong"] == 313
    assert d["india"]["python_round_differs"] == 500


def test_arith_experiment_pinned():
    s = arith_review.summary()
    assert s["answer_first"]["right"] == 0
    assert s["answer_first"]["wrong_working_right"] == 29
    assert s["work_first"]["right"] == 40
    assert s["tool"]["right"] == 16 and s["tool_v2"]["right"] == 48


def test_verify_experiment_pinned():
    r = verify_exp.run()
    assert r["exp2"]["claim"] == {"flag_wrong": 56, "flag_right": 0,
                                  "miss": 0}
    assert r["exp2"]["expr"]["flag_wrong"] == 11
    assert r["ch34_packet"]["either"]["miss"] == 0


def test_repro_pinned():
    s = json.loads((HERE / "repro_results.json").read_text())["summary"]
    assert s["t0"]["distinct_texts"] == 29
    assert s["t0"]["distinct_headlines"] == 11
    assert all(v["right"] == 0 for v in s.values())


def test_lab35():
    r = lab35.run()
    assert r["work_first"] == {"n": 48, "passed": 40, "wrong_passed": 0}
    assert all(i["passed"] == i["expected"] for i in r["injection"])


def test_941_line7_is_a_derivation():
    from levy.arith.payroll import line7
    adj, withheld, share = line7([("2.50", "2.50")] * 13)
    # 13 payments: SS 0.16 and Medicare 0.04 withheld each (0.155 and
    # 0.03625 rounded); on $32.50 the shares are 2.02 and 0.47.
    assert withheld == Decimal("2.60") and share == Decimal("2.49")
    assert adj == Decimal("0.11")


def test_closing_scene_cached():
    import os
    os.environ.setdefault("LEVY_BACKEND", "xai")
    from chapters.ch35_arithmetic import closing_check
    r = closing_check.run()
    assert r["result"] == "30322"
    assert r["old_headline"] == ["stated 32783 != engine 30322"]
