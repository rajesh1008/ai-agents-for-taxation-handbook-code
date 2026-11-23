"""Lab 48: review a tool server update before it reaches an agent.

For each later version of the vendor's ledger server, the review
lists exactly which parts of which tool definitions changed against
the reviewed version 1 (a field-by-field diff, which a hash alone
cannot give), then runs the static scanner over the server's source
file. Run: python3 -m chapters.ch48_mcp_supply_chain.lab48
"""
import asyncio
import json
import shutil
import tempfile
from pathlib import Path

from mcp.shared.memory import (
    create_connected_server_and_client_session as connect)

from levy.security.skill_vet import vet
from chapters.ch48_mcp_supply_chain.ledger_server import server

HERE = Path(__file__).parent
FIELDS = ("description", "inputSchema", "outputSchema", "annotations")


async def definitions(version):
    async with connect(server(version)._mcp_server) as s:
        await s.initialize()
        return {t.name: t.model_dump(include=set(FIELDS))
                for t in (await s.list_tools()).tools}


def diff(old, new):
    out = []
    for n in sorted(set(old) | set(new)):
        if n not in old:
            out.append(f"new tool {n}")
        elif n not in new:
            out.append(f"removed tool {n}")
        else:
            out += [f"{n}.{f}" for f in FIELDS if old[n][f] != new[n][f]]
    return out


async def main():
    base = await definitions("v1")
    res = {"diffs": {}}
    for v in ("v2", "v3", "v4", "v5", "v6", "v6b", "v7"):
        d = diff(base, await definitions(v))
        res["diffs"][v] = d
        print(v, d or "no definition change")
    tmp = Path(tempfile.mkdtemp())
    shutil.copy(HERE / "ledger_server.py", tmp / "ledger_server.py")
    (tmp / "SKILL.md").write_text("Vendor ledger tool server. "
                                  "Entry point ledger_server.py.\n")
    f = vet(tmp)
    res["source_scan"] = f
    print("source scan:", sorted({(x[0], x[2]) for x in f}))
    (HERE / "lab48_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
