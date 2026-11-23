"""Worked analysis (Chapter 49): which verification policies an
impostor defeats, from the assumptions in levy.fraud.idv.
Run: python3 -m chapters.ch49_fraud.idv_exp
"""
import json
from pathlib import Path

from levy.fraud.idv import CHECKS, POLICIES, PROFILES, matrix

HERE = Path(__file__).parent


def main():
    m = matrix()
    out = {"checks": {k: [sorted(s) for s in v] for k, v in
                      CHECKS.items()},
           "profiles": {k: sorted(v) for k, v in PROFILES.items()},
           "policies": POLICIES, "defeated": m}
    for p, row in m.items():
        print(p, [k for k, v in row.items() if v])
    (HERE / "idv_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
