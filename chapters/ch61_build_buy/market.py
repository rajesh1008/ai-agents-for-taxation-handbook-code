"""Experiment 1: a dated market map (Chapter 61).

Each row is a product announcement (Intuit's row carries the date
QuickBooks Online Accountant ends; EY and Deloitte carry the month) the author opened and dated; the
URL is in sources/sources.txt. 'claims' are the vendor's own words.
Writes market.csv and market_results.json.
Run: python3 -m chapters.ch61_build_buy.market
"""
import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
FIELDS = ["vendor", "product", "kind", "workflow", "date", "pricing",
          "claims"]
ROWS = [
    ("Thomson Reuters", "CoCounsel Tax, Audit & Accounting", "suite",
     "research;preparation;review", "2026-10-22", "not published",
     "agentic; verified calculations; MCP; UltraTax integration"),
    ("Wolters Kluwer", "CCH Axcess agentic 1040 preparation", "suite",
     "preparation;intake", "2026-10-23", "by return capacity",
     "prepares supported 1040s; evidence-linked workpapers"),
    ("Wolters Kluwer", "CCH Axcess Scan K-1 automation", "suite",
     "intake", "2026-06-29", "not published",
     "K-1 ingestion, extraction and mapping"),
    ("Intuit", "Accountant Suite with ProConnect Tax", "suite",
     "preparation;bookkeeping", "2026-12-31", "Core free; Accelerate paid",
     "QBOA discontinued 31 Dec 2026; agents with approvals"),
    ("Black Ore", "Tax Autopilot", "specialist",
     "intake;preparation;review", "2026-04-29", "not published",
     "end-to-end 1040 preparation; firm keeps sign-off"),
    ("Filed", "Filed", "specialist", "intake;preparation;review",
     "2025-05-23", "not published",
     "reads documents, enters data into existing software"),
    ("Basis", "Basis", "specialist", "bookkeeping;preparation",
     "2026-02-24", "not published",
     "completes a partnership tax workbook end to end"),
    ("Blue J", "Blue J Workflows", "specialist", "research",
     "2026-11-10", "not published", "agentic research workflows"),
    ("Bloomberg Tax", "AI Assistant", "research", "research",
     "2025-03-10", "no extra charge",
     "summaries and comparison charts from Portfolios"),
    ("Avalara", "Aviator", "indirect", "indirect", "2026-09-23",
     "no extra cost to existing customers",
     "orchestrator agent; human approval for critical actions"),
    ("Vertex", "Vertex Sol", "indirect", "indirect", "2026-10-26",
     "not published", "configurable autonomy; agent visibility"),
    ("Clear", "Clear Finance Cloud (AI)", "indirect", "indirect",
     "2026-01-29", "not published", "GST notice reduction (India)"),
    ("KPMG", "KPMG Workbench", "big4", "platform", "2025-06-17",
     "internal", "multi-agent platform under Digital Gateway (Tax)"),
    ("EY", "EY.ai Agentic Platform", "big4", "platform", "2025-03",
     "internal", "150 tax agents for 80,000 tax professionals"),
    ("Deloitte", "Zora AI", "big4", "platform", "2025-03",
     "not published", "finance agents"),
]


def main():
    with open(HERE / "market.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(ROWS)
    kinds = Counter(r[2] for r in ROWS)
    flows = Counter(x for r in ROWS for x in r[3].split(";"))
    priced = sum(r[5] not in ("not published", "internal") for r in ROWS)
    per_return = sum("return" in r[5] for r in ROWS)
    since = sum(r[4] >= "2026-01-01" for r in ROWS)
    res = {"rows": len(ROWS), "kinds": kinds, "workflows": flows,
           "with_any_pricing_statement": priced,
           "per_return_statement": per_return, "dated_2026": since}
    (HERE / "market_results.json").write_text(json.dumps(res, indent=1))
    print(res)


if __name__ == "__main__":
    main()
