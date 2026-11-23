"""Chapter 28: provision tie-outs, GloBE mapping, comparables, drafts."""
import json
from decimal import Decimal as D
from pathlib import Path

import pytest

from levy.corporate.provision_pack import check as pcheck
from levy.corporate.globe_map import globe_income, covered_taxes
from levy.corporate.pillar2 import jurisdiction_topup
from levy.corporate.tp import india_range, adjustment
from levy.corporate.tp_trail import (quant_screens, weighted_pli,
                                     quote_ok, Decision)
from levy.corporate.tp_draft import check, check_v2
from chapters.ch28_corporate_agents.provision_fixtures import packages
from chapters.ch28_corporate_agents.gmbh_accounts import (LINES, GOLD
                                                          as GMAP,
                                                          PAYROLL,
                                                          TANGIBLE)
from chapters.ch28_corporate_agents.comparables import (CANDIDATES,
                                                        GOLD, TESTED_OE,
                                                        TESTED_NCP)

HERE = Path(__file__).parent.parent / "chapters" / "ch28_corporate_agents"
EXPECTED = {"C00": [], "S01": ["P1", "P4"], "S02": ["P2", "P3"],
            "S03": ["P3", "P5"], "S04": ["P8"], "S05": ["P6"],
            "S06": ["P7"], "S07": ["P10"], "S08": ["P9"],
            "S09": ["P6"], "S10": ["P8"]}


@pytest.mark.parametrize("pid,desc,pack", packages())
def test_provision_checks(pid, desc, pack):
    assert pcheck(pack) == EXPECTED[pid]


def test_rule81_illustration_1():
    data = {"A": [(100, 12), (150, 10), (225, 35)],
            "B": [(80, 10), (125, 5), (100, 10)],
            "C": [(250, 22), (230, 26), (250, 18)],
            "D": [(180, -9), (220, 22), (150, 20)],
            "E": [(140, 21), (100, -8), (125, -5)],
            "F": [(160, 21), (120, 14), (140, 15)],
            "G": [(150, 21), (130, 12), (155, 13)]}
    plis = {k: weighted_pli({i: (D(a), D(b)) for i, (a, b) in
                             enumerate(v)}) for k, v in data.items()}
    r = india_range(list(plis.values()))
    assert round(r["low"] * 100, 1) == D("8.2")       # B
    assert round(r["high"] * 100, 2) == D("10.57")    # G
    assert round(r["median"] * 100, 0) == D("9")      # C


def test_rule81_illustration_3():
    v = [D(x) * 1000 for x in "42 43 44 44.5 45 45.25 47 48 48.15 48.35 "
         "48.45 48.48 48.5 49 49.1 49.35 49.5 49.75 50 50.15".split()]
    r = india_range(v)
    assert (r["low"], r["median"], r["high"]) == (D(47500), D(48400),
                                                  D(48750))


def test_globe_dry_run():
    g = globe_income(LINES, GMAP)
    ct = covered_taxes(LINES, GMAP, D("0.30"))
    assert (g["fanil"], g["globe"], ct) == (D(1030500), D(785500),
                                            D(257500))
    t = jurisdiction_topup(2026, g["globe"], ct, D(PAYROLL), D(TANGIBLE))
    assert t["topup"] == 0 and round(t["etr"], 4) == D("0.3278")


def test_comparables_set_and_adjustment():
    q = {c.cid: quant_screens(c) for c in CANDIDATES}
    assert sorted(k for k, v in q.items() if not all(v.values())) == [
        "C12", "C16", "C17", "C18"]
    acc = [weighted_pli(c.years) for c in CANDIDATES
           if all(q[c.cid].values()) and GOLD[c.cid] == "ACCEPT"]
    assert len(acc) == 10
    r = india_range(acc)
    assert [round(r[k] * 100, 2) for k in ("low", "median", "high")] == [
        D("8.69"), D("8.83"), D("10.34")]
    a = adjustment(TESTED_NCP, r, TESTED_OE)
    assert round(a["adjustment"], 2) == D("33.55")


def test_decision_needs_person_and_note():
    d = Decision("C09", {}, proposed="ACCEPT")
    with pytest.raises(ValueError):
        d.decide("R_EXT", "")
    with pytest.raises(ValueError):
        d.decide("R_EXT", "Rohan")              # override, no note
    d.decide("R_EXT", "Rohan", "merged with Palar Forge in FY 2025-26")
    assert d.decision == "R_EXT" and len(d.history) == 1


def test_quote_check():
    c = CANDIDATES[5]
    assert not quote_ok("Diversified across unrelated activities "
                        "without usable segment data", c.description)
    assert quote_ok("operates a resort hotel in Goa", c.description)


def test_draft_check_v2_catches_stale_law():
    f = {"numbers": [24, 4, 10, 10, 8.69, 8.83, 10.34, 8.1],
         "accepted": ["Sahyadri Design"], "tested_in_range": False}
    t = ("Sahyadri Design was accepted under Rule 10B(4); the "
         "interquartile range was 8.69% to 10.34%.")
    assert check(t, f) == []
    assert len(check_v2(t, f)) == 2


def test_pinned_experiments():
    p = json.loads((HERE / "provision_results.json").read_text())
    assert (p["ids"]["seeds_caught"], p["ids"]["exact"],
            len(p["ids"]["clean_flags"])) == (5, 0, 7)
    assert (p["work"]["seeds_caught"], p["work"]["exact"],
            p["work"]["clean_flags"]) == (9, 3, [])
    g = json.loads((HERE / "globe_map_results.json").read_text())
    assert (g["closed"]["right"], g["grounded"]["right"]) == (19, 21)
    assert g["grounded"]["wrong"] == ["G12", "G14", "G17"]
    s = json.loads((HERE / "screen_results.json").read_text())
    assert (s["right"], s["wrong"], s["quotes_ok"]) == (23, ["C09"], 23)
    lf = json.loads((HERE / "localfile_results.json").read_text())
    assert (lf["v1"]["passed_check_v1"], lf["v1"]["passed_check_v2"],
            lf["v2"]["passed_check_v2"]) == (3, 0, 0)
