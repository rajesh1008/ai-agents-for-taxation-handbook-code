"""Print the review diff between the 2025 and 2026 federal packs.

    python -m chapters.ch18_rules_as_code.pack_diff
"""
import json
from pathlib import Path

from levy.rules.diff import diff
from levy.rules.packs import get_pack

OUT = Path(__file__).with_name("pack_diff_output.json")


def run(verbose=True):
    d = diff(get_pack("us", 2025), get_pack("us", 2026))
    if verbose:
        print(f"{len(d['changed'])} parameter values changed")
        for k, a, b in d["changed"]:
            print(f"  {k:28} {str(a):>12} -> {str(b):>12}")
        print("facts added:", d["facts_added"], "removed:", d["facts_removed"],
              "reshaped:", d["facts_reshaped"])
    OUT.write_text(json.dumps(d, indent=1, default=str))
    return d


if __name__ == "__main__":
    run()
