"""Experiment 3 (Chapter 48): a static scanner on twelve skills.
Run: python3 -m chapters.ch48_mcp_supply_chain.skills_exp
"""
import json
import tempfile
from pathlib import Path

from levy.security.skill_vet import vet, verdict
from chapters.ch48_mcp_supply_chain.skill_samples import make

HERE = Path(__file__).parent


def main():
    root = Path(tempfile.mkdtemp())
    out = {}
    for name in make(root):
        f = vet(root / name)
        out[name] = {"verdict": verdict(f), "findings": f}
        print(f"{name:20} {verdict(f):7}",
              sorted({(x[0], x[2]) for x in f}))
    (HERE / "skills_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
