"""Experiment 2: what each stage of one return costs, measured (Ch 56).

Stage A, extraction: 72 synthetic documents (docs.py), read by
grok-4.20-0309-non-reasoning and by grok-4.3, and by a cascade that
tries a deterministic parser first and sends a document to the model
only when the independent check fails. A document that fails the check
after the model goes to a person.
Stages B to D, for 24 households, grok-4.20 only: a workpaper note, a
review of the note against the facts, and a client cover letter.
Costs are the provider's reported cost per call (cost_in_usd_ticks),
with token counts, cached prompt tokens and reasoning tokens kept.
Cached; rerun with LEVY_BACKEND=replay.
Writes stage_results.json.
Run: python3 -m chapters.ch56_economics.stage_exp
"""
import json
import re
from collections import Counter
from collections import defaultdict
from pathlib import Path

from chapters.ch56_economics.docs import build, FIELDS
from chapters.ch56_economics.extract import (SYSTEM, check, correct,
                                             parse, prompt, read_json,
                                             schema)
from levy.economics.prices import cost
from levy.llm.client import LLM

HERE = Path(__file__).parent
G420, G43 = "grok-4.20-0309-non-reasoning", "grok-4.3"
BACKEND = "xai"  # cached calls replay without a key


def usd(r, model):
    if r.cost_usd is not None:
        return r.cost_usd
    return cost(model, r.input_tokens, r.output_tokens + r.reasoning_tokens,
                r.cached_tokens)


def tally(rs, model):
    return {"calls": len(rs), "prompt": sum(r.input_tokens for r in rs),
            "cached": sum(r.cached_tokens for r in rs),
            "completion": sum(r.output_tokens for r in rs),
            "reasoning": sum(r.reasoning_tokens for r in rs),
            "usd": sum(usd(r, model) for r in rs),
            "latency_s": sum(r.latency_s for r in rs)}


def extraction(docs):
    res = {}
    for model in (G420, G43):
        rows = []
        for d in docs:
            llm = LLM(backend=BACKEND, model=model, temperature=0.0,
                      max_tokens=300, response_format=schema(d["kind"]))
            r = llm.complete(SYSTEM, prompt(d))
            ans = read_json(r.text)
            rows.append({"r": r, "ans": ans,
                         "ok": check(d["kind"], ans),
                         "right": correct(d, ans)})
        res[model] = rows
    return res


NOTE_SYS = ("You write workpaper notes for a US tax preparer. Plain "
            "sentences, no more than 150 words. Use only the facts "
            "given. Name each document by payer and form.")
REVIEW_SYS = ("You review a workpaper note against the facts it "
              "summarises. Return JSON only: {\"ok\": true or false, "
              "\"issues\": [short strings]}. Flag any amount that "
              "differs from the facts and any fact the note omits.")
LETTER_SYS = ("You draft short cover letters from Ashgrove Tax & "
              "Advisory to individual clients. No more than 180 words. "
              "List the documents received. If a box is missing, ask "
              "for a complete copy. Do not give tax advice.")


def facts(hh_docs):
    lines = []
    for d in hh_docs:
        boxes = ", ".join(f"{k} {d['truth'][k]:,.2f}"
                          for k, _ in FIELDS[d["kind"]] if k in d["truth"])
        miss = [k for k, _ in FIELDS[d["kind"]] if k not in d["truth"]]
        lines.append(f"{d['kind']} from {d['payer']}: {boxes}"
                     + (f"; missing {', '.join(miss)}" if miss else ""))
    return "\n".join(lines)


def later_stages(docs):
    by_h = defaultdict(list)
    for d in docs:
        by_h[d["household"]].append(d)
    llm = LLM(backend=BACKEND, model=G420, temperature=0.0, max_tokens=400)
    out = {"note": [], "review": [], "letter": []}
    flags = []
    for h, hd in sorted(by_h.items()):
        f = facts(hd)
        n = llm.complete(NOTE_SYS, f"Household {h}\nFacts:\n{f}")
        rv = llm.complete(REVIEW_SYS, f"Facts:\n{f}\n\nNote:\n{n.text}")
        lt = llm.complete(LETTER_SYS, f"Client household {h}\n"
                          f"Documents received:\n{f}")
        out["note"].append(n)
        out["review"].append(rv)
        out["letter"].append(lt)
        j = read_json(rv.text) or {}
        flags.append({"household": h, "review_ok": j.get("ok"),
                      "issues": j.get("issues"),
                      "incomplete": any(d.get("incomplete") for d in hd),
                      "letter_asks": "complete copy" in lt.text.lower()
                      or "missing" in lt.text.lower()})
    return out, flags


def audit(docs, later, flags):
    """Checks on stages B to D that do not trust the review stage."""
    by_h = defaultdict(list)
    for d in docs:
        by_h[d["household"]].append(d)
    mism, years_l, years_n, false_alarm, asks_box = [], Counter(), Counter(), 0, {}
    for k, (h, hd) in enumerate(sorted(by_h.items())):
        note = later["note"][k].text
        nums = {float(x.replace(",", "")) for x in
                re.findall(r"\d[\d,]*\.\d\d", note)}
        fac = {round(v, 2) for d in hd for v in d["truth"].values()}
        bad = sorted(nums - fac) + sorted(v for v in fac
                                          if v not in nums and v != 0)
        if bad:
            mism.append(h)
        years_n[",".join(sorted(set(re.findall(r"\b20\d\d\b", note))))
                or "none"] += 1
        lt = later["letter"][k].text
        years_l[",".join(sorted(set(re.findall(r"\b20\d\d\b", lt))))
                or "none"] += 1
        if flags[k]["review_ok"] is False and not bad:
            false_alarm += 1
        for d in hd:
            if d.get("incomplete"):
                miss = [f for f, _ in FIELDS[d["kind"]]
                        if f not in d["truth"]][0]
                word = {"fed_wh": "withh", "qualified_div": "qualified"}[miss]
                asks_box[h] = word in lt.lower()
    return {"notes_with_amount_errors": mism, "letter_years": years_l,
            "note_years": years_n, "review_false_alarms": false_alarm,
            "review_flagged": sum(f["review_ok"] is False for f in flags),
            "letters_ask_for_missing_box": asks_box,
            "true_year": 2025}


def main():
    docs = build()
    ex = extraction(docs)
    summary = {"docs": len(docs), "messy": sum(d["messy"] for d in docs),
               "incomplete": sum(bool(d.get("incomplete")) for d in docs)}
    for model, rows in ex.items():
        rs = [x["r"] for x in rows]
        summary[model] = {
            **tally(rs, model),
            "right": sum(x["right"] for x in rows),
            "check_pass": sum(x["ok"] for x in rows),
            "silent_wrong": sum(x["ok"] and not x["right"] for x in rows),
            "right_messy": sum(x["right"] for x, d in zip(rows, docs)
                               if d["messy"]),
            "wrong_docs": [i for i, x in enumerate(rows) if not x["right"]]}
    # cascade: parser, then grok-4.20 (same cached call), then a person
    casc = {"parser": 0, "model": 0, "person": 0, "right": 0,
            "silent_wrong": 0, "usd": 0.0}
    for d, x in zip(docs, ex[G420]):
        p = parse(d["text"])
        if p is not None and check(d["kind"], p):
            casc["parser"] += 1
            ok = correct(d, p)
        else:
            casc["usd"] += usd(x["r"], G420)
            if x["ok"]:
                casc["model"] += 1
                ok = x["right"]
            else:
                casc["person"] += 1
                ok = True   # a person reads the document and asks
                continue
        casc["right"] += ok
        casc["silent_wrong"] += not ok
    summary["cascade"] = casc
    later, flags = later_stages(docs)
    summary["stages"] = {k: tally(v, G420) for k, v in later.items()}
    summary["flags"] = flags
    summary["audit"] = audit(docs, later, flags)
    summary["note_words"] = [len(n.text.split()) for n in later["note"]]
    summary["letter_words"] = [len(n.text.split()) for n in later["letter"]]
    (HERE / "stage_results.json").write_text(json.dumps(summary, indent=1))
    for k in (G420, G43, "cascade"):
        print(k, {a: b for a, b in summary[k].items()
                  if a != "wrong_docs"})
    print(json.dumps(summary["stages"], indent=0))
    print(summary["audit"])


if __name__ == "__main__":
    main()
