"""Lab 53: the transfer register, and what certification would fix.

Every cross-border movement of personal data in Ashgrove's March 2028
system, with the mechanism on file. Arm 1: as is (Ashgrove not
certified under the Data Privacy Framework). Arm 2: Ashgrove US
self-certifies (it is subject to FTC jurisdiction, a DPF condition).
Collection directly from a data subject abroad is not listed as a
transfer (EDPB Guidelines 05/2021); onward movement by a controller
subject to the GDPR to a third country is.
Run: python3 -m chapters.ch53_privacy.lab53
"""
import json
from pathlib import Path

from levy.privacy.transfers import Transfer, gaps, needed

HERE = Path(__file__).parent
T = Transfer
REGISTER = [
    T("EU-resident clients' returns to Pune viewer", "EU", "IN",
      "ashgrove_pune"),
    T("UK-resident clients' returns to Pune viewer", "GB", "IN",
      "ashgrove_pune"),
    T("Northbridge GmbH secondee data to Ashgrove US", "EU", "US",
      "ashgrove_us", "SCC"),
    T("Northbridge GmbH secondee data to Pune", "EU", "IN",
      "ashgrove_pune"),
    T("Northbridge UK share-plan data to Ashgrove US", "GB", "US",
      "ashgrove_us", "IDTA"),
    T("US clients' returns to Pune viewer", "US", "IN",
      "ashgrove_pune", "consent", True),
    T("Northbridge India payroll escalations to Indianapolis", "IN",
      "US", "ashgrove_us"),
]


def run(certified):
    g = gaps(REGISTER, certified)
    return {"gaps": [t.flow for t in g],
            "needs": {t.flow: sorted(needed(t, certified))
                      for t in REGISTER}}


def main():
    out = {"as_is": run(set()), "certified": run({"ashgrove_us"})}
    for k, v in out.items():
        print(k, len(v["gaps"]), v["gaps"])
    (HERE / "lab53_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
