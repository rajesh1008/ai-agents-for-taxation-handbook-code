"""Lint Chapter 21's planning registry (names and argument lists only) and
the Chapter 22 MCP server's tools against the design rules. No model calls.

    python -m chapters.ch22_tools_mcp_a2a.lint_tools
"""
import asyncio
import json
from collections import Counter
from pathlib import Path

from mcp.shared.memory import create_connected_server_and_client_session as connect

from levy.agents.autonomy import Effect
from levy.arch.planner import REGISTRY
from levy.tools.design import ToolSpec, lint
from levy.tools.mcp_server import build

HERE = Path(__file__).parent
MCP_EFFECT = {"draft_workpaper": Effect.DRAFT}


def registry_specs():
    for t in REGISTRY.values():
        yield ToolSpec(t.name, t.doc, {"type": "object", "properties": {a: {} for a in t.args},
                                                "required": list(t.args)}, t.effect)


async def mcp_specs():
    async with connect(build()._mcp_server) as s:
        return [ToolSpec(t.name, t.description or "", t.inputSchema, MCP_EFFECT.get(t.name, Effect.READ),
                         output_schema=t.outputSchema) for t in (await s.list_tools()).tools]


def main():
    out = {}
    for label, specs in (("ch21_registry", list(registry_specs())), ("ch22_mcp_server", asyncio.run(mcp_specs()))):
        rows = [{"tool": s.name, "findings": [(f.rule, f.detail) for f in lint(s)]} for s in specs]
        out[label] = dict(tools=len(rows), clean=sum(not r["findings"] for r in rows),
                          by_rule=dict(Counter(f[0] for r in rows for f in r["findings"])), rows=rows)
        print(label, out[label]["tools"], out[label]["clean"], out[label]["by_rule"])
    (HERE / "lint_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
