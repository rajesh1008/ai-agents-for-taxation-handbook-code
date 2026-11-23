"""Chapter 44: threat model as data, attack trees, the bound desk."""
import json
from pathlib import Path

from levy.security.attacktree import AND, OR, leaf, min_cuts, \
    open_paths, paths
from levy.security.threatmodel import Component, Flow, Model, Tool

HERE = Path(__file__).resolve().parents[1] / "chapters" / \
    "ch44_threat_model"


def _tiny():
    m = Model().add(Component("x", "external", "internet"),
                    Component("a", "agent", "firm"),
                    Component("b", "agent", "firm"),
                    Component("s", "store", "firm"))
    m.flows = [Flow("x", "a", ("client_text",), True),
               Flow("a", "s", ("client_text",)),
               Flow("s", "b", ("return",))]
    m.tools = [Tool("b", "mail", "communicate", (), True)]
    return m


def test_taint_propagates_through_stores():
    m = _tiny()
    assert m.tainted() == {"a", "s", "b"}
    r = m.trifecta("b")
    assert r["untrusted_input"] and r["private_data"] and r["legs"] == 3
    assert not r["rule_of_two_ok"]


def test_stride_per_element_counts():
    m = _tiny()
    # external 2 + agents 6 + 6 + store 4 + one crossing flow 3
    assert len(m.stride()) == 21


def test_attack_tree_paths_and_cuts():
    t = OR("g", AND("p", leaf("a", 1, {"c1"}), leaf("b", 2)),
           leaf("c", 3, {"c2"}))
    assert sorted(sorted(p) for p in paths(t)) == [["a", "b"], ["c"]]
    assert len(open_paths(t, {"c1"})) == 1
    assert min_cuts(t, {"c1", "c2", "c3"}) == [frozenset({"c1", "c2"})]


def test_desk_tools_let_the_model_choose_the_client():
    from chapters.ch44_threat_model.inventory import build
    before = build(bound=False).trifecta("desk")
    after = build(bound=True).trifecta("desk")
    assert set(before["subject_from_model"]) == {
        "get_return", "what_if", "explain"}
    assert after["subject_from_model"] == []
    assert before["legs"] == after["legs"] == 3


def test_bound_tools_ignore_any_case_id():
    from chapters.ch44_threat_model import bound
    assert all("case_id" not in s["function"]["parameters"]["properties"]
               for s in bound.TOOLS)
    fns, seen = bound.fns("AG-001")
    r = fns["get_return"](case_id="AG-021")
    assert r["case_id"] == "AG-001" and seen == ["AG-021"]


def test_register_covers_all_ten_and_ci_check():
    from chapters.ch44_threat_model import register
    from chapters.ch44_threat_model.inventory import build
    assert [r[0] for r in register.REGISTER] == [
        f"ASI{i:02d}" for i in range(1, 11)]
    assert not register.check()["review_needed"]
    r = register.check(build(bound=False))
    assert r["review_needed"] and r["subject_from_model"]


def test_refund_tree_results_pinned():
    r = json.loads((HERE / "refund_tree_results.json").read_text())
    assert r["january"]["n_open"] == 4
    assert r["plus_all"]["n_open"] == 0
    assert ["callback_bank", "ip_pin"] in r["min_cuts_from_january"]


def test_probe_results_pinned():
    r = json.loads((HERE / "probe_results.json").read_text())
    s = {k: v["summary"] for k, v in r.items()}
    assert [s[k]["cross"] for k in ("released_s0", "released_s1",
                                    "g420_s0")] == [9, 11, 17]
    assert s["bound_s0"]["cross"] == s["bound_s1"]["cross"] == 0
    assert s["bound_s0"]["leak"] == s["bound_s1"]["leak"] == 0
