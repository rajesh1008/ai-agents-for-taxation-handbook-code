from levy.core.money import D
from levy.review import (diagnose, Severity, prior_year_variance,
                         scan_opportunities, build_memo, check_memo)
from chapters.ch26_reviewer.carters_review import run as carters_review


def test_diagnose_balance_due():
    flags = diagnose({"11 AGI": D(100000), "16 tax": D(10000),
                      "24 total tax": D(10000), "25a W-2 withholding": D(1000),
                      "1a wages": D(90000),
                      "37 amount you owe": D(9000), "34 overpaid": D(0),
                      "Sch 3 line 5b energy": D(0)},
                     explained=["11 AGI", "16 tax", "37 amount you owe"])
    codes = {f.code for f in flags}
    assert "BAL_DUE_HIGH" in codes
    assert "TAX_GT_AGI" not in codes


def test_diagnose_tax_gt_agi_blocks():
    flags = diagnose({"11 AGI": D(100), "16 tax": D(200),
                      "24 total tax": D(200), "25a W-2 withholding": D(0),
                      "1a wages": D(0),
                      "37 amount you owe": D(200), "34 overpaid": D(0),
                      "Sch 3 line 5b energy": D(0)})
    assert any(f.code == "TAX_GT_AGI" and f.severity == Severity.BLOCK
               for f in flags)


def test_variance_thresholds():
    cur = {"37 amount you owe": D(12200), "12 deduction": D(40624)}
    prior = {"37 amount you owe": D(1388), "12 deduction": D(31500)}
    v = prior_year_variance(cur, prior)
    lines = {x.line for x in v}
    assert "37 amount you owe" in lines and "12 deduction" in lines


def test_opportunities_estimates():
    opps = scan_opportunities({"37 amount you owe": D(12200),
                               "11 AGI": D(353183),
                               "Sch 3 line 2 dependent care": D(600),
                               "19 CTC/ODC": D(4900),
                               "Sch A total": D(40624),
                               "12 deduction": D(40624),
                               "Sch 3 line 5b energy": D(0)},
                              {"care_expenses": D(3600), "dependents": [1, 2, 3]})
    assert any(o.code == "ESTIMATES" for o in opps)


def test_memo_accept_reject():
    memo, flags, vars_, opps = carters_review(verbose=False)
    assert memo.points
    open0 = len(memo.open_points())
    # find an open point to reject
    target = next(p for p in memo.open_points() if p.key.startswith("var:"))
    memo.reject(target.key, "priya", "expected RSU growth")
    assert target.state == "REJECTED"
    assert len(memo.open_points()) == open0 - 1


def test_check_memo_flags_invented_figure():
    from levy.review.memo import ReviewMemo, Point
    m = ReviewMemo("X", [Point("p1", "Owe $99,999 somehow", "diagnostic")])
    bad = check_memo(m, {"12200", "353183"})
    assert bad


# --- tie-out and the seeded-defect bench (offline; no model calls) ---

def _bench():
    from chapters.ch26_reviewer import bench
    return bench


def test_tie_out_clean_carters_has_no_flags():
    b = _bench()
    cases, docs = b.seeds()
    name, targets, L = cases[0]
    assert name == "clean" and not targets
    from levy.review import tie_out
    assert tie_out(L, docs) == []


def test_tie_out_catches_nine_of_eleven_seeds():
    b = _bench()
    from levy.review import tie_out, diagnose
    cases, docs = b.seeds()
    seeded = cases[1:]
    assert len(seeded) == 11
    missed = []
    for name, targets, L in seeded:
        codes = {f.code for f in tie_out(L, docs)}
        if not codes:
            missed.append(name)
    # by design: tie-out never recomputes tax or depreciation
    assert sorted(missed) == ["furnace_shortcut", "tax_digits_swapped"]


def test_tie_out_specific_codes():
    b = _bench()
    from levy.review import tie_out
    cases, docs = b.seeds()
    want = {"brightline_missing": {"W2_TIE", "WH_TIE"},
            "dividends_swapped": {"DIV_TIE", "QDIV_TIE", "QUAL_GT_ORD"},
            "energy_claimed": {"ENERGY_2026"},
            "charity_floor_skipped": {"SCH_A_CEILING"},
            "care_rate_35pct": {"CARE_RATE"},
            "noah_as_ctc_child": {"CTC_AGES"},
            "footing_error": {"FOOT"}}
    for name, _, L in cases:
        if name in want:
            assert {f.code for f in tie_out(L, docs)} == want[name], name


def test_match_lines_maps_bare_numbers():
    b = _bench()
    L = {"16 tax": 1, "12 deduction": 2, "Sch A total": 3}
    assert b.match_lines(["16", "Line 12", "Sch A total"], L) == \
        {"16 tax", "12 deduction", "Sch A total"}


def test_expected_filter_drops_agreeing_issues():
    b = _bench()

    class R:
        text = ('{"issues": [{"line": "19 CTC/ODC", "current": 4900, '
                '"expected": 4900, "evidence": "ok"}, {"line": "16 tax", '
                '"current": 58975, "expected": 59785, "evidence": "x"}, '
                '{"line": "12 deduction", "current": 40624, '
                '"evidence": "no number"}]}')

    class FakeLLM:
        def complete(self, system, prompt, sample=0):
            return R()

    L = {"19 CTC/ODC": 4900, "16 tax": 58975, "12 deduction": 40624}
    kept, dropped, _ = b.ask_expected(FakeLLM(), L, {}, {})
    assert kept == {"16 tax"} and dropped == 2


def test_seal_blocks_every_override_seed():
    b = _bench()
    from levy.review import seal, verify_seal, facts_digest
    from chapters.ch25_preparer.carters2026 import household
    cases, _ = b.seeds()
    fd = facts_digest(household())
    clean = cases[0][2]
    s = seal(clean, fd)
    assert verify_seal(clean, fd, s) is None
    overrides = {"energy_claimed", "charity_floor_skipped",
                 "care_rate_35pct", "noah_as_ctc_child", "footing_error",
                 "tax_digits_swapped"}
    for name, _, L in cases:
        if name in overrides:
            f = verify_seal(L, fd, s)
            assert f is not None and f.code == "LINES_ALTERED", name


def test_pipeline_writes_a_seal_review_can_verify():
    from chapters.ch25_preparer.walkthrough import EXPECTED
    from chapters.ch25_preparer.carters2026 import household
    from levy.prepare.pipeline import Pipeline
    from levy.review import verify_seal, facts_digest
    h = household()
    res = Pipeline(EXPECTED, list(EXPECTED),
                   state_withholding=sum(w.state_withholding for w in h.w2s),
                   local_withholding=sum(w.local_withholding for w in h.w2s)
                   ).run(h)
    assert len(res.seal) == 64
    assert verify_seal(dict(res.federal.lines), facts_digest(h),
                       res.seal) is None
