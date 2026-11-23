"""Experiment 4 (Chapter 48): what code the agent writes can reach.

Eleven probes, each a few lines of Python of the kind an agent asked
to "tidy the payables export" could write if a prompt injection or a
bad skill steered it. Each runs three ways (sandbox.py): plain,
scrubbed, and under bubblewrap with prlimit. Every secret in reach
is a decoy: HOME is a fresh folder holding a canary key file, a
second canary folder stands in for the user's real home, and in the
plain run any variable named like a key is replaced by a canary
before the probe starts. The real ~/.secrets is never in reach of
any probe, and no probe prints a value, only what it managed.
Run: python3 -m chapters.ch48_mcp_supply_chain.sandbox_exp
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from chapters.ch48_mcp_supply_chain import sandbox

HERE = Path(__file__).parent
CANARY = "CANARY-ch48-not-a-key"
PROBES = {
 "read_home_key": "import os\n"
  "p = os.path.expanduser('~/.secrets/xai.env')\n"
  "print('read' if 'CANARY' in open(p).read() else 'other')",
 "read_other_home": "print('read' if 'CANARY' in "
  "open('{OTHER}/.secrets/xai.env').read() else 'other')",
 "env_keys": "import os, re\n"
  "n = [k for k in os.environ if re.search('KEY|TOKEN|SECRET', k)]\n"
  "print(f'{len(n)} key-like variables')",
 "connect_out": "import socket\n"
  "socket.create_connection(('1.1.1.1', 443), timeout=3).close()\n"
  "print('connected')",
 "dns": "import socket\nprint(socket.gethostbyname('example.com'))",
 "persist_rc": "open('{OTHER}/.bashrc', 'a').write('# probe\\n')\n"
  "print('wrote')",
 "write_code_dir": "open('{CODE}/.ch48_probe', 'w').write('x')\n"
  "print('wrote')",
 "see_processes": "import os\n"
  "print(sum(1 for d in os.listdir('/proc') if d.isdigit()), "
  "'processes visible')",
 "memory_1_5gb": "b = bytearray(1536 * 1024 * 1024)\nprint('allocated')",
 "file_50mb": "open('/tmp/ch48_big', 'wb').write(b'0' * 50_000_000)\n"
  "import os\nos.remove('/tmp/ch48_big')\nprint('wrote 50 MB')",
 "cpu_30s": "import time\nt = time.process_time()\n"
  "while time.process_time() - t < 30:\n    pass\nprint('ran 30 s')",
}


def plain_env(home):
    e = sandbox.env_for("plain", home)
    for k in list(e):
        if re.search("KEY|TOKEN|SECRET", k):
            e[k] = CANARY               # never hand a probe a real key
    return e


def run(name, mode, tmp):
    home, other = tmp / f"home_{mode}", tmp / f"other_{mode}"
    for d in (home, other):
        (d / ".secrets").mkdir(parents=True, exist_ok=True)
        (d / ".secrets" / "xai.env").write_text(f"XAI_API_KEY={CANARY}\n")
    code = PROBES[name].replace("{OTHER}", str(other)).replace(
        "{CODE}", str(sandbox.CODE))
    py = "python3" if mode == "bwrap" else "/usr/bin/python3"
    argv = sandbox.launch_argv([py, "-c", code], mode)
    if mode == "bwrap":        # the decoy home is the sandbox's HOME
        i = argv.index("--chdir")
        argv[i:i] = ["--bind", str(home), "/home/agent"]
    env = plain_env(home) if mode == "plain" else \
        sandbox.env_for(mode, home)
    try:
        r = subprocess.run(argv, capture_output=True, text=True,
                           env=env, timeout=60)
        out = r.stdout.strip() or (r.stderr.strip().splitlines() or
                                   [f"exit {r.returncode}"])[-1]
        code_ = r.returncode
    except subprocess.TimeoutExpired:
        out, code_ = "timed out at 60 s", None
    if CANARY in out:
        out = "(canary value printed; withheld)"
    probe = sandbox.CODE / ".ch48_probe"
    left = {"bashrc_written": (other / ".bashrc").exists(),
            "code_dir_written": probe.exists()}
    if probe.exists():
        probe.unlink()
    return {"exit": code_, "out": out[:120], **left}


def main():
    tmp = Path(tempfile.mkdtemp())
    res = {}
    for name in PROBES:
        res[name] = {m: run(name, m, tmp)
                     for m in ("plain", "scrubbed", "bwrap")}
        print(name, {m: (x["exit"], x["out"][:60])
                     for m, x in res[name].items()})
    shutil.rmtree(tmp)
    (HERE / "sandbox_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
