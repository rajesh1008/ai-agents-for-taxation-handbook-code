import pytest
from chapters.ch05_work_map.score import (Opportunity, decide, load,
                                          quadrant)


def op(**kw):
    base = dict(id="X", actor="firm", layer="preparation", name="x",
                volume=4, effort=3, error_cost=3, determinism=3,
                judgement=2, data_ready=4, risk=2)
    base.update(kw)
    return Opportunity(**base)


def test_inventory_has_80_unique_items_and_six_actors():
    ops = load()
    assert len(ops) == 80
    assert len({o.id for o in ops}) == 80
    assert len({o.actor for o in ops}) == 6


def test_low_value_is_left_alone():
    assert decide(op(volume=1, effort=3, error_cost=3)) == "leave"


def test_deterministic_low_judgement_goes_to_code():
    assert decide(op(determinism=5, judgement=1)) == "code"


def test_advice_and_representation_always_keep_a_human():
    for layer in ("advice", "representation"):
        assert decide(op(layer=layer)) == "agent+human"
        assert decide(op(layer=layer, determinism=5,
                         judgement=1)) == "agent+human"


def test_high_risk_keeps_a_human():
    assert decide(op(risk=4)) == "agent+human"


def test_otherwise_bounded_agent():
    assert decide(op()) == "agent-bounded"


def test_quadrants():
    assert quadrant(op(volume=5, effort=3, data_ready=5, judgement=1,
                       risk=1)) == "do first"
    assert quadrant(op(volume=1, effort=2, error_cost=2, data_ready=1,
                       judgement=5, risk=5)) == "avoid"


def test_error_cost_counts_toward_value():
    assert op(effort=1, error_cost=5).value == op(effort=3,
                                                  error_cost=3).value


def test_bad_scores_rejected(tmp_path):
    p = tmp_path / "o.csv"
    p.write_text("id,actor,layer,name,volume,effort,error_cost,"
                 "determinism,judgement,data_ready,risk\n"
                 "Z1,firm,preparation,x,9,1,1,1,1,1,1\n")
    with pytest.raises(ValueError):
        load(p)
