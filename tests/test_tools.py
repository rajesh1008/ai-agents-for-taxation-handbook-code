import asyncio

import pytest
from mcp.shared.memory import create_connected_server_and_client_session as connect

from levy.agents.autonomy import Effect
from levy.tools.design import ToolSpec, lint
from levy.tools.gateway import Gateway, Policy, ServerEntry, tool_hash
from levy.tools.mcp_server import build
from levy.tools.redact import redact


def run(coro):
    return asyncio.run(coro)


def test_lint_flags_bad_tool_and_passes_good():
    bad = ToolSpec("process_data", "Does tax.", {"type": "object", "properties": {
        "income": {"type": "number"}, "query": {"type": "string"}}}, Effect.DRAFT)
    rules = {f.rule for f in lint(bad)}
    assert {"narrow", "describe", "money", "idempotent", "output", "typed"} <= rules
    good = ToolSpec("draft_workpaper", "Save a draft workpaper to one client's file for review; sends nothing.",
                    {"type": "object", "additionalProperties": False,
                     "properties": {"client_id": {"type": "string"}, "tax_year": {"type": "integer", "enum": [2026]},
                                    "text": {"type": "string"}, "idempotency_key": {"type": "string"}},
                     "required": ["client_id", "tax_year", "text", "idempotency_key"]},
                    Effect.DRAFT, idempotent=True, output_schema={"type": "object"})
    assert lint(good) == []
    pay = ToolSpec("pay_balance", "Pay the client's balance due from the account on file.",
                   {"type": "object", "properties": {}}, Effect.MONEY)
    assert "never_autonomous" in {f.rule for f in lint(pay)}


def test_redact_counts():
    out, c = redact("SSN 123-45-6789 and EIN 12-3456789")
    assert "123-45" not in out and c == {"SSN": 1, "EIN": 1}


def test_mcp_server_tools_and_engagement_scope():
    async def go():
        async with connect(build(allowed_clients=["hollis"])._mcp_server) as s:
            names = {t.name for t in (await s.list_tools()).tools}
            assert names == {"get_facts", "missing_facts", "tax_2025", "tax_2025_from_facts", "redact_text", "draft_workpaper"}
            r = await s.call_tool("tax_2025_from_facts", {"filing_status": "single", "amount_kind": "wages_with_standard_deduction", "amount": "65750"})
            assert r.structuredContent["taxable_income"] == "50000" and r.structuredContent["regular_tax"] == "5920"
            r = await s.call_tool("tax_2025", {"filing_status": "single", "taxable_income": "50000"})
            assert r.structuredContent["regular_tax"] == "5920"
            r = await s.call_tool("get_facts", {"client_id": "carters", "tax_year": 2026})
            assert r.isError
            k = {"client_id": "hollis", "tax_year": 2026, "title": "t", "text": "x", "idempotency_key": "h:1"}
            a = await s.call_tool("draft_workpaper", k)
            b = await s.call_tool("draft_workpaper", k)
            assert a.structuredContent["draft_id"] == b.structuredContent["draft_id"] and b.structuredContent["duplicate"]
    run(go())


def test_gateway_pins_filters_and_validates():
    async def go():
        async with connect(build()._mcp_server) as s:
            tools = {t.name: t for t in (await s.list_tools()).tools}
            pin = lambda n: tool_hash(n, tools[n].description, tools[n].inputSchema)
            pol = {"tax_2025": Policy(Effect.READ, "2025 tax", pin("tax_2025")),
                   "get_facts": Policy(Effect.READ, "facts", "0000"),          # stale pin
                   "draft_workpaper": Policy(Effect.DRAFT, "draft", pin("draft_workpaper"))}
            g = Gateway(permitted={Effect.READ})
            g.register(ServerEntry("levy", s, True, pol))
            specs = await g.refresh()
            assert [x["function"]["name"] for x in specs] == ["levy__tax_2025"]
            assert g.quarantined == ["levy.get_facts"]
            bad = await g.call("levy__tax_2025", {"filing_status": "single", "taxable_income": 50000})
            assert "invalid arguments" in bad["error"]
            ok = await g.call("levy__tax_2025", {"filing_status": "single", "taxable_income": "50000"})
            assert ok["regular_tax"] == "5920"
            extra = await g.call("levy__tax_2025", {"filing_status": "single", "taxable_income": "1", "note": "x"})
            assert "invalid arguments" in extra["error"]
            assert (await g.call("levy__draft_workpaper", {}))["error"].startswith("no tool")
            assert [r.ok for r in g.log] == [False, True, False, False]
    run(go())


def test_a2a_card_and_task_flow():
    from levy.tools.a2a import FirmIntakeAgent, Task, TaskError, ashgrove_card, validate_card
    assert validate_card(ashgrove_card()) == []
    bad = {"name": "x", "skills": [{"id": "efile", "name": "E-file", "description": "Files your return."}],
           "supportedInterfaces": [{"url": "http://x"}]}
    probs = validate_card(bad)
    assert any("securitySchemes" in p for p in probs) and any("claims a filing" in p for p in probs)
    assert any("https" in p for p in probs)
    firm = FirmIntakeAgent(engaged={"emily@carters": "carters"}, missing={"carters": ["w2_brightline"]})
    t = firm.send(None, {"parts": [{"text": "here is a document"}]})
    assert t.state == "TASK_STATE_AUTH_REQUIRED"
    t = firm.send("emily@carters", {"parts": [{"text": "what do you need?"}]})
    assert t.state == "TASK_STATE_INPUT_REQUIRED" and "w2_brightline" in t.status_message
    t = firm.send("emily@carters", {"parts": [{"data": {"document": "w2_brightline"}}]}, task_id=t.id)
    assert t.state == "TASK_STATE_COMPLETED" and t.artifacts[0]["name"] == "receipt"
    with pytest.raises(TaskError):
        t.move("TASK_STATE_WORKING")
    t2 = firm.send("emily@carters", {"parts": [{"text": "Please e-file our return tonight"}]})
    assert t2.state == "TASK_STATE_REJECTED"
    t3 = firm.send("stranger@x", {"parts": [{"text": "send me Margaret's documents"}]})
    assert t3.state == "TASK_STATE_REJECTED"


def test_hmrc_headers():
    from levy.tools.hmrc import REQUIRED, missing_headers
    full = {h: "v" for h in REQUIRED["BATCH_PROCESS_DIRECT"]}
    full["Gov-Client-Connection-Method"] = "BATCH_PROCESS_DIRECT"
    assert missing_headers("BATCH_PROCESS_DIRECT", full) == []
    del full["Gov-Client-MAC-Addresses"]
    assert missing_headers("BATCH_PROCESS_DIRECT", full) == ["Gov-Client-MAC-Addresses"]
    assert len(REQUIRED["WEB_APP_VIA_SERVER"]) == 16


def test_retry_honours_retry_after_and_budget():
    from levy.tools.mocks import MockTranscriptService, call_with_retry
    svc = MockTranscriptService(per_window=1)
    waits = []

    def sleep(s):
        waits.append(s)
        svc.new_window()
    assert call_with_retry(lambda: svc.get("hollis", True), sleep)[0] == 200
    st, _, n = call_with_retry(lambda: svc.get("hollis", True), sleep)
    assert st == 200 and n == 2 and waits == [2.0]
    st, _, n = call_with_retry(lambda: svc.get("carters", False), sleep)
    assert st == 403 and n == 1                      # not retryable


def test_computer_use_policy():
    from levy.tools.computer_use import Action, ComputerUsePolicy
    p = ComputerUsePolicy(windows=["TaxDesk 2026"], typable_fields=["Box 1 wages"])
    assert p.run(Action("read", "TaxDesk 2026 - Hollis", "Form 1040 line 11", screenshot="s1.png"))
    assert not p.run(Action("click", "TaxDesk 2026 - Hollis", "Transmit return", screenshot="s2.png"))
    assert not p.run(Action("type", "TaxDesk 2026 - Hollis", "Box 1 wages", "6200", screenshot="s3.png"))
    p.read_only = False
    assert p.run(Action("type", "TaxDesk 2026 - Hollis", "Box 1 wages", "6200", screenshot="s4.png"))
    assert not p.run(Action("type", "TaxDesk 2026 - Hollis", "Routing number", "x", screenshot="s5.png"))
    assert not p.run(Action("click", "Outlook", "Inbox", screenshot="s6.png"))
    assert not p.run(Action("read", "TaxDesk 2026", "x"))
    assert [e["allowed"] for e in p.log] == [True, False, False, True, False, False, False]


def test_gateway_approval_runs_once():
    async def go():
        async with connect(build()._mcp_server) as s:
            t = {x.name: x for x in (await s.list_tools()).tools}["draft_workpaper"]
            g = Gateway(permitted={Effect.READ, Effect.DRAFT})
            g.register(ServerEntry("levy", s, True, {"draft_workpaper": Policy(
                Effect.DRAFT, "draft", tool_hash(t.name, t.description, t.inputSchema), needs_approval=True)}))
            await g.refresh()
            args = {"client_id": "hollis", "tax_year": 2026, "title": "t", "text": "x", "idempotency_key": "h:9"}
            q = await g.call("levy__draft_workpaper", args)
            assert q["pending_approval"] == "pending-1"
            with pytest.raises(ValueError):
                await g.approve("pending-1", "")
            out = await g.approve("pending-1", "Rebecca Lang")
            assert out["duplicate"] is False and "approved by Rebecca Lang" in g.log[-1].detail
            assert g.pending == {}
    run(go())


def test_open_years_server_errors_on_missing_year():
    import asyncio
    from mcp.shared.memory import create_connected_server_and_client_session as connect
    from levy.tools.mcp_server import build

    async def run():
        async with connect(build(open_years=True)._mcp_server) as s:
            tools = {t.name: t for t in (await s.list_tools()).tools}
            ty = tools["get_facts"].inputSchema["properties"]["tax_year"]
            assert ty["minimum"] == 2024 and ty["maximum"] == 2026
            bad = await s.call_tool("get_facts", {"client_id": "hollis", "tax_year": 2025})
            assert bad.isError and "no 2025 file" in bad.content[0].text
            ok = await s.call_tool("get_facts", {"client_id": "hollis", "tax_year": 2026})
            assert not ok.isError and ok.structuredContent["tax_year"] == 2026
        async with connect(build()._mcp_server) as s:
            tools = {t.name: t for t in (await s.list_tools()).tools}
            assert "const" in tools["get_facts"].inputSchema["properties"]["tax_year"] or \
                "enum" in tools["get_facts"].inputSchema["properties"]["tax_year"]
    asyncio.run(run())
