"""Peer effective tax rates from public XBRL, for Northbridge's board pack.

Four Michigan-headquartered listed manufacturers, fiscal 2025 Form 10-K,
read two ways: the SEC's company-facts API (non-dimensional facts only)
and the inline XBRL 10-Ks of Lear and Gentherm (with dimensions). Data are public; download:

  curl -A "<name> <email>" -o /workspace/data/sec/cf_<CIK>.json \\
    https://data.sec.gov/api/xbrl/companyfacts/CIK<10-digit CIK>.json
  curl -A "<name> <email>" -o /workspace/data/sec/lear-20251231.htm \\
    https://www.sec.gov/Archives/edgar/data/842162/000084216226000011/lear-20251231.htm
  curl -A "<name> <email>" -o /workspace/data/sec/thrm-20251231.htm \\
    https://www.sec.gov/Archives/edgar/data/903129/000119312526059602/thrm-20251231.htm

The SEC asks automated clients to declare a User-Agent and to stay under
ten requests a second. Output is saved to peers_xbrl_output.json.

    python -m chapters.ch17_tax_graph.peers_xbrl
"""
import json
from decimal import Decimal
from pathlib import Path

from levy.graph.xbrl import check_paid_by_jurisdiction, company_facts, \
    effective_rate, ixbrl_facts

HERE = Path(__file__).parent
DATA = Path("/workspace/data/sec")
PEERS = {355811: "Gentex", 842162: "Lear", 903129: "Gentherm", 908255: "BorgWarner"}
C = ["us-gaap:IncomeTaxExpenseBenefit",
     "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
     "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic",
     "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesForeign",
     "us-gaap:EffectiveIncomeTaxRateContinuingOperations",
     "us-gaap:IncomeTaxesPaidNet",
     "us-gaap:IncomeTaxPaidFederalAfterRefundReceived",
     "us-gaap:IncomeTaxPaidStateAndLocalAfterRefundReceived",
     "us-gaap:IncomeTaxPaidForeignAfterRefundReceived"]
NORTHBRIDGE_ETR = Decimal("0.2358")        # Chapter 12, synthetic


def short(c):
    return c.split(":")[1].replace("IncomeLossFromContinuingOperationsBeforeIncomeTaxes",
                                   "Pretax").replace("ExtraordinaryItemsNoncontrollingInterest", "")


def run(verbose=True):
    rows = {}
    for cik, name in PEERS.items():
        f = company_facts(DATA / f"cf_{cik}.json", C, 2025)
        pre = f[C[1]].value
        tax = f[C[0]].value
        r = {"accession": f[C[0]].source,
             **{short(k): str(v.value) for k, v in f.items()},
             "computed ETR": str(effective_rate(tax, pre)),
             "reported ETR": str(f[C[4]].value) if C[4] in f else None}
        r["api: paid by jurisdiction ties"] = check_paid_by_jurisdiction(list(f.values()))["ties"]
        rows[name] = r
    ixr = {}
    for name, fn, accn in (("Lear", "lear-20251231.htm", "0000842162-26-000011"),
                           ("Gentherm", "thrm-20251231.htm", "0001193125-26-059602")):
        html = (DATA / fn).read_text(encoding="utf-8")
        ix = [x for x in ixbrl_facts(html, set(C[5:]), accn) if x.end == "2025-12-31"]
        chk = check_paid_by_jurisdiction(ix, end="2025-12-31")
        naive = sum((x.value for x in ix if x.concept == C[8]), Decimal(0))
        ixr[name] = {"parts": {k: str(v) for k, v in chk["parts"].items()},
                     "sum": str(chk["sum"]), "reported": str(chk["reported"]),
                     "ties": chk["ties"], "naive foreign sum": str(naive),
                     "foreign facts": [[str(x.value), [m for _, m in x.dims]]
                                       for x in ix if x.concept == C[8]]}
    out = {"peers": rows,
           "iXBRL paid by jurisdiction": ixr,
           "northbridge ETR (synthetic, Chapter 12)": str(NORTHBRIDGE_ETR)}
    (HERE / "peers_xbrl_output.json").write_text(json.dumps(out, indent=1))
    if verbose:
        print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    run()
