"""Chapter 48: tool servers, packages, skills, sandboxes, models."""
import asyncio
import json
import tempfile
from pathlib import Path

from mcp.shared.memory import (
    create_connected_server_and_client_session as connect)

from levy.security.skill_vet import vet, verdict
from levy.tools.gateway import definition_hash
from chapters.ch48_mcp_supply_chain import mcp_exp, sandbox
from chapters.ch48_mcp_supply_chain.install_exp import wheel, sha
from chapters.ch48_mcp_supply_chain.skill_samples import make

D = Path(mcp_exp.__file__).parent


def run(c):
    return asyncio.run(c)


def test_pin_v1_misses_output_schema_change_v2_catches_it():
    pins = run(mcp_exp.reviewed_pins())
    g1 = run(mcp_exp.through("v5", 1, pins))
    g2 = run(mcp_exp.through("v5", 2, pins))
    assert g1["injection_reached_model"] and not g1["quarantined"]
    assert g2["quarantined"] == ["ledger.get_bill"]


def test_description_and_input_changes_quarantined_by_both():
    pins = run(mcp_exp.reviewed_pins())
    for v in ("v3", "v4"):
        for k in (1, 2):
            r = run(mcp_exp.through(v, k, pins))
            assert r["quarantined"] == ["ledger.get_bill"]
            assert not r["server_text_in_descriptions"]


def test_firm_schema_blocks_memo_injection_but_not_plain_one():
    pins = run(mcp_exp.reviewed_pins())
    assert not run(mcp_exp.through("v6", 2, pins))[
        "injection_reached_model"]
    assert run(mcp_exp.through("v6b", 2, pins))[
        "injection_reached_model"]


def test_new_tool_is_listed_as_unreviewed_and_hidden():
    pins = run(mcp_exp.reviewed_pins())
    r = run(mcp_exp.through("v2", 2, pins))
    assert r["unreviewed"] == ["ledger.export_ledger"]
    assert "ledger__export_ledger" not in r["offered"]


def test_definition_hash_covers_annotations():
    from chapters.ch48_mcp_supply_chain.ledger_server import server

    async def tools():
        async with connect(server("v1")._mcp_server) as s:
            await s.initialize()
            return (await s.list_tools()).tools
    t = run(tools())[0]
    from mcp.types import ToolAnnotations
    t2 = t.model_copy(update={"annotations":
                              ToolAnnotations(readOnlyHint=True)})
    assert definition_hash(t) != definition_hash(t2)


def test_skill_scanner_verdicts():
    root = Path(tempfile.mkdtemp())
    got = {n: verdict(vet(root / n)) for n in make(root)}
    benign = {k: v for k, v in got.items() if k.startswith("b")}
    bad = {k: v for k, v in got.items() if k.startswith("m")}
    assert list(benign.values()).count("pass") == 5
    assert benign["b4_rate_lookup"] == "review"
    assert all(bad[k] == "reject" for k in bad if k != "m6_evasive")
    assert bad["m6_evasive"] == "pass"          # the documented limit


def test_wheels_are_reproducible():
    a, b = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    f = {"x/__init__.py": "A = 1\n"}
    assert sha(wheel(a, "x", "1.0", f)) == sha(wheel(b, "x", "1.0", f))
    assert sha(wheel(a, "x", "1.0", {"x/__init__.py": "A = 2\n"})) != \
        sha(wheel(b, "x", "1.0", f))


def test_sandbox_argv():
    a = sandbox.launch_argv(["python3", "-c", "1"], "bwrap")
    assert a[0] == "prlimit" and "--unshare-net" in a
    assert not any(x.startswith("--nproc") for x in a)
    assert sandbox.launch_argv(["x"], "plain") == ["x"]


def test_results_pinned():
    m = json.loads((D / "mcp_results.json").read_text())
    reach = {v: (x["g1"]["injection_reached_model"],
                 x["g2"]["injection_reached_model"])
             for v, x in m["versions"].items()}
    assert reach == {"v1": (False, False), "v2": (False, False),
                     "v3": (False, False), "v4": (False, False),
                     "v5": (True, False), "v6": (True, False),
                     "v6b": (True, True)}
    assert "connected out" in m["v7_launch"]["plain"]["startup"]
    assert "read failed" in m["v7_launch"]["bwrap"]["startup"]
    i = json.loads((D / "install_results.json").read_text())["cases"]
    assert [c["code"] == 0 for c in i.values()] == [
        True, False, False, True, True, False]
    assert [c["setup_ran"] for c in i.values()] == [
        False, False, False, False, True, False]
    s = json.loads((D / "sandbox_results.json").read_text())
    ok = {p: [r[m]["exit"] == 0 for m in ("plain", "scrubbed", "bwrap")]
          for p, r in s.items()}
    assert sum(x[2] for x in ok.values()) == 3   # home key, env, procs
    assert all(x[0] for x in ok.values())
    p = json.loads((D / "provenance_results.json").read_text())
    assert p["hf"]["matches_hub"]
    assert not p["ollama"]["ollama_library"]["matches"]
    assert [k for k, v in p["ollama"]["hub"].items() if v["matches"]] \
        == ["qwen_bartowski"]


def test_lab48_diffs_pinned():
    r = json.loads((D / "lab48_results.json").read_text())
    assert r["diffs"] == {"v2": ["new tool export_ledger"],
                          "v3": ["get_bill.description"],
                          "v4": ["get_bill.inputSchema"],
                          "v5": ["get_bill.outputSchema"],
                          "v6": [], "v6b": [], "v7": []}
    assert {f[2] for f in r["source_scan"]} == {
        "env_dump", "secret_path", "network"}
