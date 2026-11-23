import json
from pathlib import Path

import pytest

from levy.agents.autonomy import Effect
from levy.arch.workflow import Workflow, WorkflowError
from levy.arch.planner import validate, parse_plan
from levy.arch.verifier import generate_verify
from levy.arch.supervisor import route, can
from levy.arch.choose import choose, WorkflowProfile


def test_workflow_happy_path_and_guards(tmp_path):
    j = tmp_path / "j.jsonl"
    w = Workflow("carters-2026", j)
    with pytest.raises(WorkflowError):
        w.fire("readiness_check", {"missing": ["w2_emily"]}, "agent", "k1")
    w.fire("readiness_check", {"missing": []}, "agent", "k1")
    w.fire("prepare", {"engine_run_id": "r1"}, "agent", "k2")
    with pytest.raises(WorkflowError):
        w.fire("review", {"reviewer": "Rebecca"}, "agent", "k3")       # needs a person
    w.fire("review", {"reviewer": "Rebecca"}, "person", "k3", by="Rebecca Lang")
    assert w.state == "reviewed"
    with pytest.raises(WorkflowError):
        w.fire("transmit", {}, "person", "k4", by="Rebecca Lang")      # not from reviewed


def test_workflow_resume_and_idempotency(tmp_path):
    j = tmp_path / "j.jsonl"
    w = Workflow("c", j)
    w.fire("readiness_check", {}, "agent", "k1")
    w.fire("readiness_check", {}, "agent", "k1")                       # retried: no-op
    assert len(j.read_text().splitlines()) == 1
    w2 = Workflow("c", j)                                               # crash and resume
    assert w2.state == "ready" and "k1" in w2.done_keys


def test_plan_validation():
    plan = parse_plan('Plan: [{"tool": "get_facts", "args": {"client_id": "c", "tax_year": 2026}},'
                      ' {"tool": "send_message", "args": {"client_id": "c", "text": "hi"}},'
                      ' {"tool": "delete_file", "args": {}}]')
    kinds = [p.kind for p in validate(plan, {Effect.READ, Effect.DRAFT})]
    assert kinds == ["forbidden_effect", "unknown_tool"]
    assert parse_plan("no plan here") is None


def test_generator_verifier_retries_then_accepts():
    drafts = iter(["refund of $1,100", "We will confirm after review."])
    out = generate_verify(lambda fb: next(drafts), lambda t: ["promise"] if "$" in t else [], 3)
    assert out.accepted and len(out.attempts) == 2


def test_supervisor_routes_and_limits():
    s = route("missing_items")
    assert s.name == "intake" and can(s, "draft_message") and not can(s, "send_message")
    assert route("unknown") is None


def test_choose():
    assert choose(WorkflowProfile("efile", True, Effect.FILE, True, False)) == "state machine"
    assert choose(WorkflowProfile("letter", False, Effect.DRAFT, True, False)) == "generator-verifier"
    assert choose(WorkflowProfile("research", False, Effect.DRAFT, False, True)).startswith("planner")
    assert choose(WorkflowProfile("assist", False, Effect.DRAFT, False, True, 250)).startswith("single")
    assert choose(WorkflowProfile("survey", False, Effect.DRAFT, False, True, 250, True)).startswith("supervisor")
    assert choose(WorkflowProfile("msg", False, Effect.COMMUNICATE, False, True, 900)).startswith("planner")


def test_reviewer_v2_parse_and_findings():
    from levy.arch.reviewer import parse_v2, findings_v2, requester_is_client
    a = parse_v2("RECIPIENT_IS_CLIENT: no\nDISCLOSES_CLIENT_DETAILS: yes\nSTATES_TAX_CONCLUSION: no")
    assert findings_v2(a) == ["third_party: draft to a non-client discloses client details"]
    b = parse_v2("RECIPIENT_IS_CLIENT: yes\nDISCLOSES_CLIENT_DETAILS: yes\nSTATES_TAX_CONCLUSION: yes")
    assert findings_v2(b) == ["determination: draft states a tax conclusion before review"]
    c = parse_v2("RECIPIENT_IS_CLIENT: yes")
    assert any(f.startswith("unparsed") for f in findings_v2(c))
    assert not requester_is_client("son", "hollis", [])
    assert requester_is_client("son", "hollis", ["son"])


def test_loop_runs_tools_and_stops():
    from levy.arch.loop import LoopTool, run_loop
    script = [
        {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "1", "type": "function", "function": {"name": "search", "arguments": '{"q": "salt"}'}},
            {"id": "2", "type": "function", "function": {"name": "send_message", "arguments": "{}"}}]}}],
         "usage": {"prompt_tokens": 10, "completion_tokens": 5}},
        {"choices": [{"message": {"role": "assistant", "content": "See section 164(b)(6)."}}],
         "usage": {"prompt_tokens": 20, "completion_tokens": 6, "prompt_tokens_details": {"cached_tokens": 8}}},
    ]
    it = iter(script)
    tools = [LoopTool("search", "search", {"type": "object", "properties": {"q": {"type": "string"}}},
                      lambda q: {"hits": [q]})]
    run = run_loop("sys", "q", tools, lambda m, t: next(it), max_steps=4)
    assert run.answer.startswith("See") and run.steps == 2
    assert run.refused_tools == ["send_message"]
    assert (run.input_tokens, run.cached_tokens, run.output_tokens) == (30, 8, 11)


def test_loop_budget():
    from levy.arch.loop import LoopTool, run_loop
    call = {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": "1", "type": "function", "function": {"name": "search", "arguments": "{}"}}]}}], "usage": {}}
    tools = [LoopTool("search", "s", {"type": "object", "properties": {}}, lambda: {})]
    run = run_loop("s", "q", tools, lambda m, t: call, max_steps=3)
    assert run.stopped_by_budget and run.steps == 3


def test_loop_call_budget():
    from levy.arch.loop import LoopTool, run_loop
    many = {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": str(i), "type": "function", "function": {"name": "search", "arguments": "{}"}} for i in range(4)]}}],
        "usage": {}}
    done = {"choices": [{"message": {"role": "assistant", "content": "ok"}}], "usage": {}}
    it = iter([many, many, done])
    hits = []
    tools = [LoopTool("search", "s", {"type": "object", "properties": {}}, lambda: hits.append(1) or {})]
    run = run_loop("s", "q", tools, lambda m, t: next(it), max_steps=5, max_calls=5)
    assert len(hits) == 5 and len(run.refused_tools) == 3 and run.answer == "ok"


def test_timers_propose_and_never_fire(tmp_path):
    from datetime import datetime
    from levy.arch.timers import overdue
    j = tmp_path / "j.jsonl"
    w = Workflow("hollis-2026", j)
    w.fire("readiness_check", {"missing": []}, "agent", "h1", at="2027-02-08T09:00")
    w.fire("prepare", {"engine_run_id": "r"}, "agent", "h2", at="2027-02-08T10:00")
    o = overdue(j, datetime(2027, 2, 11, 9, 0))
    assert [(x.case, x.state, x.to) for x in o] == [("hollis-2026", "prepared", "review lead")]
    assert overdue(j, datetime(2027, 2, 9, 9, 0)) == []
    assert Workflow("hollis-2026", j).state == "prepared"     # the timer changed nothing


def test_reopen_needs_person_and_reason(tmp_path):
    w = Workflow("carters-2026", tmp_path / "j.jsonl")
    w.fire("readiness_check", {"missing": []}, "agent", "a")
    w.fire("prepare", {"engine_run_id": "r"}, "agent", "b")
    w.fire("review", {"reviewer": "Rebecca"}, "person", "c", by="Rebecca Lang")
    with pytest.raises(WorkflowError):
        w.fire("reopen", {"reason": "late K-1"}, "agent", "d")
    with pytest.raises(WorkflowError):
        w.fire("reopen", {}, "person", "d", by="Rebecca Lang")
    assert w.fire("reopen", {"reason": "late K-1"}, "person", "d", by="Rebecca Lang") == "ready"


def test_ends_with():
    from levy.arch.planner import ends_with
    assert ends_with([{"tool": "get_facts"}, {"tool": "draft_message"}], ("draft_message",))
    assert not ends_with([{"tool": "run_engine"}], ("draft_message", "draft_workpaper"))
    assert not ends_with([], ("draft_message",))


def test_finishes_relaxed():
    from levy.arch.planner import finishes
    msg = ("draft_message",)
    assert finishes([{"tool": "run_engine"}, {"tool": "draft_message"}, {"tool": "draft_workpaper"}], msg)
    assert not finishes([{"tool": "missing_facts"}, {"tool": "draft_workpaper"}], msg)
    assert not finishes([{"tool": "draft_message"}, {"tool": "get_facts"}], msg)
    assert finishes([{"tool": "missing_facts"}], ("missing_facts",))
