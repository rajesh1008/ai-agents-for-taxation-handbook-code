"""Chapter 31: payroll filings, W-9s and TIN matching, India TDS; experiments pinned."""
import json
from datetime import date
from pathlib import Path

from levy.core.money import D
from levy.payroll.filings import due_date, deposit_due_monthly, w3_from_941s
from levy.payroll.tinmatch import name_control, simulate_match
from levy.payroll.india_tds import deposit_due, PAN
from chapters.ch31_payroll_agents import casa_reyes_q2 as C
from chapters.ch31_payroll_agents import w9_set as W
from chapters.ch31_payroll_agents import northbridge_india_tds as N

HERE = Path(__file__).resolve().parents[1] / "chapters" / "ch31_payroll_agents"


def test_due_dates():
    assert due_date(2027, 2) == date(2027, 8, 2)        # 31 July 2027 is a Saturday
    assert deposit_due_monthly(date(2027, 4, 1)) == date(2027, 5, 17)
    assert deposit_due_monthly(date(2027, 5, 1)) == date(2027, 6, 15)
    assert deposit_due(date(2027, 5, 20)) == date(2027, 6, 7)
    assert deposit_due(date(2028, 3, 31)) == date(2028, 4, 30)


def test_casa_reyes_941():
    e = C.engine()
    assert e["1"] == 8 and e["2"] == D("75047.31") and e["3"] == D("4361.47")
    assert e["5a"] == D("51632.31") and e["5b"] == D("23415")
    assert e["5e"] == D("11482.24") and e["7"] == D("0.03") and e["12"] == D("15843.74")
    assert sum(e["16 months"]) == e["12"] and e["16 residue"] == D("-0.05")


def test_casa_reyes_findings():
    f = C.findings()
    assert f["tie_out"] == ["line 1: return 9 vs engine 8"]
    assert [r["days_late"] for r in f["deposits"]] == [0, 2, 0]
    assert f["ftd_penalty_may"] == D("93.81")
    assert f["gl_vs_register"] == D("2230.77")


def test_w3_reconciliation_keys():
    w3 = w3_from_941s([C.engine()])
    assert w3["W-3 box 7 (social security tips)"] == D("23415")


def test_name_control_and_match():
    assert name_control("Daniel O'Brien", True) == "OBRI"
    assert name_control("The Grill Doctors LLC", False) == "GRIL"
    codes = {r[0]: r[4] for r in W.run(verbose=False)}
    assert {k: v for k, v in codes.items() if v} == {"W02": 3, "W06": 2, "W07": 3}
    assert simulate_match(W.IRS, "Sweet Ana's Bakery", "352930164", "ein", True) == 3


def test_india_tds_checker():
    from chapters.ch31_payroll_agents.northbridge_india_tds import gold_hits
    from levy.payroll.india_tds import check
    assert all(gold_hits(check(N.ROWS, N.CHALLANS)).values())
    assert not PAN.match("ABCPJ1234") and PAN.match("AXJPJ5518D")


def test_inject():
    from chapters.ch31_payroll_agents.inject import run
    rows = {r["fault"]: r["fired"] for r in run(verbose=False)["rows"]}
    assert rows["A $400 tip report never entered in payroll"] == []
    assert rows["$100 moved from June to May on line 16"] == ["return vs register"]
    assert rows["Tips not posted to the ledger"] == ["ledger vs register"]


def test_pinned_experiments():
    e1 = json.loads((HERE / "exp941_results.json").read_text())
    strict = lambda ok: sum(v for k, v in ok.items() if "lenient" not in k)
    assert [strict(r["ok"]) for r in e1["compute"]] == [0, 0, 0]
    assert [strict(r["ok"]) for r in e1["totals"]] == [3, 5, 7]
    assert not any(r["ok"]["12"] for r in e1["compute"] + e1["totals"])
    from chapters.ch31_payroll_agents.tieout_review import summary as s1
    assert [r["found"] for r in s1()] == [["GL", "LINE1"], ["GL"], ["GL", "LINE1"]]
    assert [r["false"] for r in s1()] == [6, 10, 9]
    e2 = json.loads((HERE / "w9_results.json").read_text())["rows"]
    names = [sum(v["name_ok"] for v in r["score"].values()) for r in e2]
    forms = [sum(v["form_ok"] for v in r["score"].values()) for r in e2]
    assert names == [12, 12, 7] and forms == [10, 11, 11]
    assert not any(r["score"]["W02"]["problem_flagged"] for r in e2)
    assert all(r["score"]["W05"]["model"]["form"] == "1099-NEC" for r in e2)
    from chapters.ch31_payroll_agents.tds_review import summary as s3
    assert [r["found"] for r in s3()] == [["D2", "D3", "D4"], ["D2"], ["D1", "D2", "D3"]]
    assert [r["false"] for r in s3()] == [1, 5, 4]


def test_lab_variations():
    """The outcomes Lab 31 tells the reader to expect."""
    from dataclasses import replace
    from levy.payroll.india_tds import check
    from levy.payroll.tinmatch import payee_record
    rows = [replace(r, amount=D(17000)) if r.id == "R13" else r for r in N.ROWS]
    assert not N.gold_hits(check(rows, N.CHALLANS))["D4"]
    ch = [replace(c, deposited_on=date(2027, 6, 7)) if c.id == "C-MAY" else c
          for c in N.CHALLANS]
    assert not [f for f in check(N.ROWS, ch) if "late" in f["defect"]]
    w05 = [w for w in W.W9S if w.id == "W05"][0]
    assert payee_record(replace(w05, classification="llc_c"))["form_if_over_threshold"] is None
    assert payee_record(replace(w05, classification="llc_p"))["form_if_over_threshold"] == "1099-NEC"
    assert C.failure_to_deposit(D("4690.53"), (date(2027, 6, 23) - date(2027, 6, 15)).days) == D("234.53")
