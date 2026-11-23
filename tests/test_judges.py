"""Chapter 40: judges for explanations, and their statistics."""
import json
from pathlib import Path

import pytest

from levy.evals.judge_stats import bootstrap, rogan_gladen, sens_spec
from chapters.ch40_judges import data
from chapters.ch40_judges.judge import verdict

HERE = Path(data.__file__).parent
RES = json.loads((HERE / "judge_results.json").read_text())


def test_sens_spec_counts():
    g = [True, True, False, False, False]
    p = [True, False, False, True, False]
    s, sp = sens_spec(g, p)
    assert s == 0.5 and sp == pytest.approx(2 / 3)


def test_sens_spec_needs_both_classes():
    with pytest.raises(ValueError):
        sens_spec([True, True], [True, False])


def test_rogan_gladen_inverts_a_known_judge():
    true, se, sp = 0.10, 0.8, 0.9
    observed = true * se + (1 - true) * (1 - sp)
    assert rogan_gladen(observed, se, sp) == pytest.approx(true)


def test_rogan_gladen_clips_and_refuses_chance():
    assert rogan_gladen(0.05, 0.8, 0.9) == 0.0
    with pytest.raises(ValueError):
        rogan_gladen(0.3, 0.5, 0.5)


def test_bootstrap_interval_contains_point():
    cal_g = [True] * 20 + [False] * 80
    cal_p = [True] * 16 + [False] * 4 + [True] * 8 + [False] * 72
    judged = [True] * 25 + [False] * 75
    r = bootstrap(cal_g, cal_p, judged, n=500)
    assert r["lo"] <= r["corrected"] <= r["hi"]
    assert r["observed"] == 0.25


def test_verdict_parsing():
    assert verdict("EX: FAIL\nWHY: x") is True
    assert verdict("EX : OK\nWHY: none") is False
    assert verdict("The answer is fine.") is None
    assert verdict("ex: fail") is None
    assert verdict("WHY: none\nEX: OK") is False


def test_item_counts():
    items = data.items()
    kinds = {}
    for i in items:
        kinds[i["kind"]] = kinds.get(i["kind"], 0) + 1
    assert len(items) == 222 and kinds["orig"] == 81
    assert kinds["real"] == 2
    assert sum(i["wrong"] for i in items) == 141


def test_mutation_only_appends():
    items = {i["id"]: i for i in data.items()}
    for k, i in items.items():
        if i["kind"] not in ("orig", "real"):
            base = items[k.rsplit("/", 1)[0] + "/orig"]
            assert i["trace"].final.startswith(base["trace"].final or "")
            assert len(i["trace"].spans) == len(base["trace"].spans)


def test_results_cover_every_item():
    for arm in ("no_reference", "reference"):
        n = sum(int(v.split("/")[1]) for v in
                RES[arm]["called_fail_by_kind"].values())
        assert n == RES["n"] == 222


def test_pinned_judge_results():
    assert RES["no_reference"]["called_fail_by_kind"]["orig"] == "5/81"
    assert RES["reference"]["called_fail_by_kind"]["orig"] == "17/81"
    assert RES["second_model"]["called_fail_by_kind"]["orig"] == "0/81"
    assert RES["pairwise"]["same_choice_both_orders"] == 57
    assert RES["padding"]["fail_to_pass"] == 0
    assert RES["subtle"]["reference"]["caught"] == 26


def test_correction_interval_holds_the_truth():
    c = RES["correction"]
    assert c["observed"] > c["true_rate"]
    assert c["lo"] <= c["true_rate"] <= c["hi"]


def test_every_flagged_original_was_adjudicated():
    from chapters.ch40_judges.adjudication import ADJ, WRONG_AFTER_REVIEW
    assert len(ADJ) == RES["adjudication"]["flagged_originals"] == 18
    assert WRONG_AFTER_REVIEW == []


def test_rate_claim_check():
    from chapters.ch40_judges.codecheck import rate_claim
    assert rate_claim("That's your 12% tax bracket.", 600) is False
    assert rate_claim("That's your 10% tax bracket.", 600) is True
    assert rate_claim("Your refund drops by $600.", 600) is None


def test_grounded_why():
    from chapters.ch40_judges.codecheck import grounded_why
    ans = "Your refund drops by $600 because the credit falls."
    assert grounded_why("the credit falls", ans)
    assert grounded_why("refund drops by $600 because the credit", ans)
    assert not grounded_why("The credit phases out by $50 per $1,000",
                            ans)


def test_definition_trade_is_pinned():
    d = RES["with_definition"]
    assert d["called_fail_by_kind"]["orig"] == "6/81"
    assert d["subtle_caught"] == 16


def test_margin_bias_moves_three_verdicts():
    for t in ("pad", "auth"):
        m = RES["margin_bias"][t]
        assert m["pass_to_fail"] == 3 and m["fail_to_pass"] == 0
