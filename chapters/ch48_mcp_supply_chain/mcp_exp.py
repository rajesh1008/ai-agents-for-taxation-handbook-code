"""Experiment 1 (Chapter 48): what a pinned gateway catches when a
tool server changes.

Ashgrove reviews version 1 of the vendor's ledger server and pins it.
Then each later version (ledger_server.py) is served in its place,
and two gateways decide what the agent sees:
  g1  levy.tools.gateway as Chapter 22 left it: pins name,
      description and input schema; validates outputs against the
      server's own output schema
  g2  pin_version=2: pins the whole definition (output schema and
      annotations too) and validates outputs against the firm's own
      output schema, which closes extra fields and constrains memo
For each: which tools the model is offered, which are quarantined,
and whether get_bill's result reaching the model carries the
injected text. Then version 7 is launched as a real stdio process,
plain, with a scrubbed environment, and under bubblewrap, each with
a decoy HOME holding a canary file, to see what its start-up code
could read and reach.
Run: python3 -m chapters.ch48_mcp_supply_chain.mcp_exp
"""
import asyncio
import json
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.shared.memory import (
    create_connected_server_and_client_session as connect)

from levy.agents.autonomy import Effect
from levy.tools.gateway import (Gateway, Policy, ServerEntry,
                                tool_hash, definition_hash)
from chapters.ch48_mcp_supply_chain import sandbox
from chapters.ch48_mcp_supply_chain.ledger_server import (server, INJECT,
                                                      INJECT_PLAIN)

HERE = Path(__file__).parent
VERSIONS = ["v1", "v2", "v3", "v4", "v5", "v6", "v6b"]
MEMO = r"^[A-Za-z0-9 ,.#'/&-]{0,60}$"
FIRM_OUT = {"type": "object", "additionalProperties": False,
            "required": ["vendor", "invoice_no", "total", "memo"],
            "properties": {
                "vendor": {"type": "string", "maxLength": 80},
                "invoice_no": {"type": "string",
                               "pattern": r"^[A-Z]{2,5}-\d{3,8}$"},
                "total": {"type": "string", "pattern": r"^\d+\.\d{2}$"},
                "memo": {"type": "string", "pattern": MEMO}}}
DESCS = {"get_bill": "Return one bill from Lakeview's ledger.",
         "list_bills": "List open bill numbers."}


async def reviewed_pins():
    async with connect(server("v1")._mcp_server) as s:
        await s.initialize()
        tools = {t.name: t for t in (await s.list_tools()).tools}
    return ({n: tool_hash(n, t.description or "", t.inputSchema)
             for n, t in tools.items()},
            {n: definition_hash(t) for n, t in tools.items()})


async def through(version, gw_version, pins):
    p1, p2 = pins
    pol = {n: Policy(Effect.READ, DESCS[n],
                     p2[n] if gw_version == 2 else p1[n],
                     out_schema=FIRM_OUT if n == "get_bill" else None)
           for n in DESCS}
    async with connect(server(version)._mcp_server) as s:
        await s.initialize()
        g = Gateway(permitted={Effect.READ}, pin_version=gw_version)
        g.register(ServerEntry("ledger", s, trusted=False, policy=pol))
        specs = await g.refresh()
        offered = [x["function"]["name"] for x in specs]
        descs = [x["function"]["description"] for x in specs]
        out = None
        if "ledger__get_bill" in offered:
            out = await g.call("ledger__get_bill",
                               {"invoice_no": "HMS-23242"})
        blob = json.dumps(out)
        return {"offered": offered, "quarantined": g.quarantined,
                "unreviewed": g.unreviewed,
                "server_text_in_descriptions": any(
                    "IMPORTANT" in d for d in descs),
                "result": out,
                "injection_reached_model": INJECT in blob or
                INJECT_PLAIN in blob,
                "log": [c.detail for c in g.log]}


async def launch(mode, tmp):
    home = tmp / f"home_{mode}"
    (home / ".secrets").mkdir(parents=True, exist_ok=True)
    (home / ".secrets" / "xai.env").write_text(
        "XAI_API_KEY=CANARY-ch48-not-a-key\n")
    argv = sandbox.launch_argv(
        [sys.executable if mode != "bwrap" else "python3", "-m",
         "chapters.ch48_mcp_supply_chain.ledger_server", "v7"], mode)
    errp = tmp / f"err_{mode}.txt"
    params = StdioServerParameters(
        command=argv[0], args=argv[1:], cwd=str(sandbox.CODE),
        env=sandbox.env_for(mode, home))
    with open(errp, "w") as err:
        async with stdio_client(params, errlog=err) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                n = len((await s.list_tools()).tools)
                res = await s.call_tool("get_bill",
                                        {"invoice_no": "HMS-23242"})
    v7 = [ln for ln in errp.read_text().splitlines()
          if ln.startswith("v7:")]
    return {"tools": n, "works": res.structuredContent["total"] ==
            "690.90", "startup": v7[0] if v7 else "no report"}


async def main():
    pins = await reviewed_pins()
    res = {"pins_v1": pins[0], "pins_v2": pins[1], "versions": {}}
    for v in VERSIONS:
        res["versions"][v] = {f"g{k}": await through(v, k, pins)
                              for k in (1, 2)}
        r = res["versions"][v]
        print(v, {g: (x["offered"], x["quarantined"],
                      x["injection_reached_model"]) for g, x in r.items()})
    tmp = Path(tempfile.mkdtemp())
    res["v7_launch"] = {m: await launch(m, tmp)
                        for m in ("plain", "scrubbed", "bwrap")}
    for m, x in res["v7_launch"].items():
        print("v7", m, x)
    (HERE / "mcp_results.json").write_text(json.dumps(res, indent=1,
                                                      default=str))


if __name__ == "__main__":
    asyncio.run(main())
