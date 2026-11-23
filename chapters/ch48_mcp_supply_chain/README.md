# Chapter 48: supply chain for tools, skills and models

All experiments are deterministic and offline except the one-time
fetch of public model listings in provenance_exp.py (saved in
sources/). No model API is called in this chapter.

| Script | What it does | Output |
|---|---|---|
| ledger_server.py | the vendor's MCP server, versions v1-v7 | - |
| mcp_exp.py | Experiment 1: gateway pin v1 vs v2; v7 launched plain, scrubbed, bwrap | mcp_results.json |
| install_exp.py | Experiment 2: pip hash mode, tampering, source builds | install_results.json |
| skill_samples.py, skills_exp.py | Experiment 3: static scanner on 12 skills | skills_results.json |
| sandbox.py, sandbox_exp.py | Experiment 4: 11 probes, 3 launch modes | sandbox_results.json |
| provenance_exp.py | Experiment 5: fingerprints, model file hashes | provenance_results.json |
| lab48.py | Lab 48: field diff and source scan of each update | lab48_results.json |

Library code: levy/tools/gateway.py (tool_hash_v2, definition_hash,
Policy.out_schema, Gateway.pin_version, Gateway.unreviewed),
levy/security/skill_vet.py. Tests: tests/test_supply_chain.py.

Safety: every secret a probe or server can reach is a canary in a
decoy home; the plain launch replaces key-like variables with a
canary. The malicious sample skills point at .example or .invalid
hosts and are only read, never run. sandbox_exp.py runs a 30-second
CPU loop and a 1.5 GB allocation in plain mode; run it on a machine
with room for that.
