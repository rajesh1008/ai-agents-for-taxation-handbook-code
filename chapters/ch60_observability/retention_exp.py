"""Experiment 4: retention and legal hold over twelve seasons
(Chapter 60).

Ashgrove files 4,300 individual returns a season, filed seasons 2028
to 2039 (tax years 2027 to 2038), all filed on 10 April for
simplicity. Each return leaves the record classes in
levy/obs/retention.py, with sizes measured in this chapter's
Experiments 1 to 3 (ledger rows, prompt and reply text, operational
spans) and Experiment 2's lineage graph for the Carters.
Legal holds: examinations at 0.22% of returns, the coverage the IRS
Data Book 2025 (Table 3-1) reports for tax year 2021 returns with
total positive income of $200,000 to $500,000; placed 18 months after
filing and released 24 months later (timing ILLUSTRATIVE). Erasure
requests from former clients: 10 a year from 2031 (ILLUSTRATIVE).
Compares the policy with keeping everything, at the end of each year
2028-2040: stored megabytes, returns whose readable text is still held
(the exposure if the store leaked), and what holds and erasure
requests did.
No model calls. Writes retention_results.json.
Run: python3 -m chapters.ch60_observability.retention_exp
"""
import json
import random
from datetime import date
from pathlib import Path

from levy.obs.retention import Hold, Item, decide, erasure

HERE = Path(__file__).parent
RETURNS = 4300
EXAM_RATE = 20305 / 9597600 + 757 / 9597600   # TY2021, $200k-$500k TPI


def sizes():
    tr = json.loads((HERE / "trace_results.json").read_text())["none"]
    mk = json.loads((HERE / "merkle_results.json").read_text())
    ln = json.loads((HERE / "lineage_results.json").read_text())
    per = tr["returns"]
    return {"ledger_row": mk["bytes"] / RETURNS,
            "prompt_text": tr["content_bytes_if_attached"] / per,
            "trace_ops": tr["bytes"] / per,
            "lineage": len(json.dumps(ln["per_fact"])) + 60 * ln["edges"],
            "review_record": 4 * 180,
            "form_8879": 0}


def main():
    sz = sizes()
    rng = random.Random(60)
    classes = list(sz)
    holds, items = [], []
    for season in range(2028, 2040):
        filed = date(season, 4, 10)
        for r in range(RETURNS):
            client = f"C{r:04d}"          # same clients each year
            for c in classes:
                items.append(Item(c, client, season - 1, filed, filed,
                                  date(season, 4, 15)))
            if rng.random() < EXAM_RATE:
                placed = date(season + 1, 10, 10)
                holds.append(Hold(client, (season - 1,), "examination",
                                  placed, date(season + 3, 10, 10)))
    out = {"exam_rate": round(EXAM_RATE, 5), "holds": len(holds),
           "bytes_per_return": {k: round(v) for k, v in sz.items()},
           "years": {}}
    for y in range(2028, 2041):
        today = date(y, 12, 31)
        kept = text_returns = held = redacted = deleted = 0
        keep_all = 0
        for it in items:
            if it.filed > today:
                continue
            b = sz[it.cls]
            keep_all += b
            d = decide(it, today, holds)
            if d in ("keep", "hold"):
                kept += b
                if it.cls == "prompt_text":
                    text_returns += 1
                held += d == "hold"
            elif d == "redact_text":
                redacted += 1
            else:
                deleted += 1
        all_text = sum(1 for it in items if it.cls == "prompt_text"
                       and it.filed <= today)
        out["years"][y] = {"policy_mb": round(kept / 1e6, 1),
                           "keep_all_mb": round(keep_all / 1e6, 1),
                           "returns_with_text_policy": text_returns,
                           "returns_with_text_keep_all": all_text,
                           "records_on_hold_past_period": held,
                           "texts_redacted": redacted,
                           "records_deleted": deleted}
    # erasure requests from former clients, 2031-2040
    er = {"restrict": 0, "erase": 0}
    for y in range(2031, 2041):
        for _ in range(10):
            c = f"C{rng.randrange(RETURNS):04d}"
            today = date(y, rng.randrange(1, 13), 1)
            for it in items:
                if it.client == c and it.filed <= today and \
                        it.cls in ("prompt_text", "ledger_row"):
                    er[erasure(it, today, holds)] += 1
    out["erasure_record_outcomes"] = er
    (HERE / "retention_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
