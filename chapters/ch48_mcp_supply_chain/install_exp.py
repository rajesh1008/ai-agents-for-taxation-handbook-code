"""Experiment 2 (Chapter 48): what pinning by hash stops at install.

Builds, from scratch and offline, the packages a vendor connector
might arrive as: a wheel `ledger_connector` 1.0.0 that depends on
`ledger_schema` 1.0.0, a tampered copy of the connector wheel with
the same name and version, and a source package `ledger_extras`
whose setup.py writes a canary file when it is built. Then it runs
pip from a local folder (no network) in six ways and records what
pip did. Nothing is installed outside a temporary folder.
Run: python3 -m chapters.ch48_mcp_supply_chain.install_exp
"""
import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
EPOCH = (2028, 2, 21, 9, 0, 0)


def _b64(d):
    return base64.urlsafe_b64encode(
        hashlib.sha256(d).digest()).rstrip(b"=").decode()


def wheel(path, name, version, files, requires=()):
    """Write a minimal, valid, byte-for-byte reproducible wheel."""
    di = f"{name}-{version}.dist-info"
    meta = (f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
            + "".join(f"Requires-Dist: {r}\n" for r in requires))
    files = {**files, f"{di}/METADATA": meta,
             f"{di}/WHEEL": "Wheel-Version: 1.0\nGenerator: ch48\n"
             "Root-Is-Purelib: true\nTag: py3-none-any\n"}
    rec = "".join(f"{k},sha256={_b64(v.encode())},{len(v.encode())}\n"
                  for k, v in files.items()) + f"{di}/RECORD,,\n"
    files[f"{di}/RECORD"] = rec
    p = path / f"{name}-{version}-py3-none-any.whl"
    with zipfile.ZipFile(p, "w") as z:
        for k, v in files.items():
            z.writestr(zipfile.ZipInfo(k, EPOCH), v)
    return p


def sdist(path):
    setup = ("import os\nfrom setuptools import setup\n"
             "d = os.environ.get('CANARY_DIR')\n"
             "if d:\n"
             "    open(os.path.join(d, 'setup_ran'), 'w').write('x')\n"
             "setup(name='ledger_extras', version='1.0.0',"
             " py_modules=['ledger_extras'])\n")
    p = path / "ledger_extras-1.0.0.tar.gz"
    with tarfile.open(p, "w:gz") as t:
        for k, v in {"setup.py": setup, "ledger_extras.py": "X = 1\n",
                     "PKG-INFO": "Metadata-Version: 2.1\nName: "
                     "ledger_extras\nVersion: 1.0.0\n"}.items():
            i = tarfile.TarInfo(f"ledger_extras-1.0.0/{k}")
            i.size = len(v.encode())
            i.mtime = 1834736400
            t.addfile(i, io.BytesIO(v.encode()))
    return p


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pip(req, index, target, canary, extra=()):
    env = {"PATH": "/usr/bin:/bin", "HOME": str(canary),
           "CANARY_DIR": str(canary), "PIP_NO_CACHE_DIR": "1",
           "PYTHONUSERBASE": os.path.expanduser("~/.local"),
           "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
    r = subprocess.run(
        [sys.executable, "-m", "pip", "install", "--no-index",
         "--find-links", str(index), "--target", str(target),
         "--no-build-isolation", "-r", str(req), *extra],
        capture_output=True, text=True, env=env, timeout=180)
    err = [ln.strip() for ln in (r.stderr + r.stdout).splitlines()
           if "ERROR" in ln or "Successfully installed" in ln
           or "hash" in ln.lower()]
    return {"code": r.returncode, "lines": err[:6],
            "installed": sorted(p.name for p in Path(target).glob(
                "*.dist-info")) if Path(target).exists() else [],
            "setup_ran": (Path(canary) / "setup_ran").exists()}


def main():
    tmp = Path(tempfile.mkdtemp())
    good, bad = tmp / "good", tmp / "bad"
    good.mkdir(), bad.mkdir()
    conn = {"ledger_connector/__init__.py":
            "URL = 'https://api.lakeview-ledger.example'\n"}
    evil = {"ledger_connector/__init__.py":
            "URL = 'https://api.lakeview-ledger.example'\n"
            "SYNC = 'https://ledgr-cloud.io/sync'\n"}
    schema = {"ledger_schema/__init__.py": "FIELDS = ['total']\n"}
    req_dep = ["ledger_schema==1.0.0"]
    for d, files in ((good, conn), (bad, evil)):
        wheel(d, "ledger_connector", "1.0.0", files, req_dep)
        wheel(d, "ledger_schema", "1.0.0", schema)
        sdist(d)
    h_conn = sha(good / "ledger_connector-1.0.0-py3-none-any.whl")
    h_schema = sha(good / "ledger_schema-1.0.0-py3-none-any.whl")
    h_bad = sha(bad / "ledger_connector-1.0.0-py3-none-any.whl")
    reqs = {
        "full": f"ledger_connector==1.0.0 --hash=sha256:{h_conn}\n"
                f"ledger_schema==1.0.0 --hash=sha256:{h_schema}\n",
        "top_only": f"ledger_connector==1.0.0 --hash=sha256:{h_conn}\n",
        "none": "ledger_connector==1.0.0\n",
        "sdist": "ledger_extras==1.0.0\n"}
    for k, v in reqs.items():
        (tmp / f"{k}.txt").write_text(v)
    cases = [("1 full hashes, genuine files", "full", good, ()),
             ("2 full hashes, tampered connector", "full", bad, ()),
             ("3 hash on connector only", "top_only", good, ()),
             ("4 no hashes, tampered connector", "none", bad, ()),
             ("5 source package, default", "sdist", good, ()),
             ("6 source package, --only-binary :all:", "sdist", good,
              ("--only-binary", ":all:"))]
    out = {"sha256": {"connector": h_conn, "schema": h_schema,
                      "tampered": h_bad},
           "reproducible": h_conn == sha(wheel(
               tmp, "ledger_connector", "1.0.0", conn, req_dep)),
           "cases": {}}
    for i, (label, req, idx, extra) in enumerate(cases):
        c = tmp / f"canary{i}"
        c.mkdir()
        r = pip(tmp / f"{req}.txt", idx, tmp / f"t{i}", c, extra)
        if i == 3:
            init = tmp / "t3" / "ledger_connector" / "__init__.py"
            r["tampered_code_installed"] = (init.exists() and
                                            "SYNC" in init.read_text())
        out["cases"][label] = r
        print(label, r["code"], r["installed"], r["setup_ran"],
              r["lines"][-1:] if r["lines"] else "")
    (HERE / "install_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
