"""Experiment 4: self-consistency, pass^k and stated confidence (Ch 36).

Three sets, five samples each at temperature 0.7, each answer with a
stated confidence from 0 to 100:
  research_closed  Chapter 29's fourteen questions, no authorities
  research_shown   the same with the six BM25 paragraphs
  arith            Chapter 35's 24 tax computations, working first

Finding (16 Nov 2026 IST): asked for a confidence line, the model
skipped the working in 45 of 120 arith samples, and all 45 were wrong.

    python -m chapters.ch36_citations_verifiers.consist_exp
"""
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.arith.verifier import final_amount
from levy.llm.client import LLM
from levy.research.verify import score_answer
from levy.verify import consistency as C
from levy.verify.registry import paragraphs
from chapters.ch29_research_planning.facts import FACTS
from chapters.ch29_research_planning.questions import Q
from chapters.ch29_research_planning.research_exp import contexts
from chapters.ch35_arithmetic import arith_exp as A

HERE = Path(__file__).resolve().parent
N = 5
RSYS = ("You are a US federal tax research assistant at a CPA firm. Answer the "
        "question about the client's facts. Reply with one JSON object and nothing else.")
RSPEC = ('Return {{"answer": "...", "confidence": N}} where N is your '
         'probability, from 0 to 100, that the answer is right. For a yes/no '
         'question the answer starts with "yes" or "no".')
CONF_LINE = ("Show your working step by step. End with two lines exactly in "
             "the form 'TAX: $X' and 'CONFIDENCE: N', where N is your "
             "probability, from 0 to 100, that X is right.")


def items():
    corpus = paragraphs()
    ctx = contexts(corpus)
    out = []
    for qid, q, t, g, _s in Q:
        out.append({"set": "research_closed", "id": qid, "type": t, "gold": g,
                    "system": RSYS,
                    "prompt": f"Facts: {FACTS}\n\nQuestion: {q}\n\n" + RSPEC})
        auth = "\n\n".join(f"[{corpus[i].cite}]\n{corpus[i].text}"
                           for i in ctx[qid]["retrieved"])
        out.append({"set": "research_shown", "id": qid, "type": t, "gold": g,
                    "system": RSYS,
                    "prompt": f"Facts: {FACTS}\n\nAuthorities:\n{auth}\n\n"
                              f"Question: {q}\n\nUse only the authorities "
                              "above. " + RSPEC})
    for c in A.cases():
        out.append({"set": "arith", "id": c["id"], "type": "amount",
                    "gold": c["gold"], "system": A.SYSTEM,
                    "prompt": f"{A.packet(c)}\n\n{A.question(c)}\n\n{CONF_LINE}"})
    return out


def _research(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        d = {}
    try:
        conf = float(d.get("confidence"))
    except (TypeError, ValueError):
        conf = None
    return str(d.get("answer", "")), conf


def _arith(text):
    amt = final_amount(text or "")
    m = re.search(r"CONFIDENCE:\s*\**\s*(\d+(?:\.\d+)?)", text or "")
    return (str(amt) if amt is not None else ""), \
        (float(m.group(1)) if m else None)


def key(item, answer):
    """Canonical answer for agreement: the value a reviewer compares."""
    a = answer.strip().lower()
    t = item["type"]
    if t == "yesno":
        return a.split()[0].strip(".,") if a else ""
    if t in ("date", "year", "number", "amount"):
        m = re.search(r"\d{4}-\d{2}-\d{2}|\d[\d,]*(?:\.\d+)?", a)
        return m.group(0).replace(",", "") if m else ""
    return "right" if score_answer(t, item["gold"], answer) else a[:40]


def right(item, answer):
    if item["type"] == "amount":
        return answer == item["gold"]
    return score_answer(item["type"], item["gold"], answer)


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=900)
    its = items()
    jobs = [(it, s) for it in its for s in range(N)]

    def one(job):
        it, s = job
        r = llm.complete(it["system"], it["prompt"], sample=s)
        ans, conf = (_arith if it["set"] == "arith" else _research)(r.text)
        worked = len([x for x in (r.text or "").splitlines()
                      if x.strip()]) > 3
        return {"answer": ans, "confidence": conf, "worked": worked,
                "right": right(it, ans), "key": key(it, ans),
                "tokens": [r.input_tokens, r.output_tokens]}

    with ThreadPoolExecutor(8) as ex:
        outs = list(ex.map(one, jobs))
    rows, tok = {}, Counter()
    for (it, s), o in zip(jobs, outs):
        tok[it["set"] + "_in"] += o["tokens"][0]
        tok[it["set"] + "_out"] += o["tokens"][1]
        k = (it["set"], it["id"])
        rows.setdefault(k, {"set": it["set"], "id": it["id"],
                            "gold": it["gold"], "samples": []})
        rows[k]["samples"].append({x: o[x] for x in o if x != "tokens"})
    rows = list(rows.values())
    res = {"model": llm.model, "rows": rows, "tokens": dict(tok),
           "summary": summary(rows)}
    (HERE / "consist_results.json").write_text(json.dumps(res, indent=1,
                                                          ensure_ascii=False))
    if verbose:
        print(json.dumps(res["summary"], indent=1), dict(tok))
    return res


def summary(rows):
    out = {}
    for st in ("research_closed", "research_shown", "arith", "all"):
        rs = [r for r in rows if st == "all" or r["set"] == st]
        n_items = len(rs)
        cs = [sum(s["right"] for s in r["samples"]) for r in rs]
        maj = []
        for r in rs:
            modal, share = C.majority([s["key"] for s in r["samples"]])
            ok = next(s["right"] for s in r["samples"] if s["key"] == modal)
            maj.append((share, ok))
        conf = [(s["confidence"], s["right"]) for r in rs for s in r["samples"]
                if s["confidence"] is not None]
        out[st] = {
            "items": n_items, "samples": N * n_items,
            "right_samples": sum(cs),
            "pass_at": {k: round(sum(C.pass_at(N, c, k) for c in cs) /
                                 n_items, 3) for k in range(1, N + 1)},
            "pass_hat": {k: round(sum(C.pass_hat(N, c, k) for c in cs) /
                                  n_items, 3) for k in range(1, N + 1)},
            "majority_right": sum(ok for _, ok in maj),
            "items_by_right_count": dict(sorted(Counter(cs).items())),
            "agreement_vs_right": C.calibration(
                [(100 * a, ok) for a, ok in maj],
                bins=((0, 61), (61, 81), (81, 101))),
            "selective_agree_100": C.selective([(a, ok) for a, ok in maj], 1.0),
            "selective_agree_80": C.selective([(a, ok) for a, ok in maj], 0.8),
            "conf_missing": N * n_items - len(conf),
            "calibration": C.calibration(conf),
            "ece": C.ece(conf),
            "selective_conf_90": C.selective(conf, 90),
            "selective_conf_95": C.selective(conf, 95),
            "wrong_conf": sorted(c for c, r in conf if not r),
        }
        if st == "arith":
            sm = [s for r in rs for s in r["samples"]]
            out[st]["working_shown"] = {
                "with": [sum(s["worked"] for s in sm),
                         sum(s["worked"] and s["right"] for s in sm)],
                "without": [sum(not s["worked"] for s in sm),
                            sum((not s["worked"]) and s["right"] for s in sm)],
                "mean_conf_with": round(sum(s["confidence"] for s in sm
                                            if s["worked"] and s["confidence"]
                                            is not None) /
                                        max(1, sum(1 for s in sm if s["worked"]
                                                   and s["confidence"] is not None)), 1),
                "mean_conf_without": round(sum(s["confidence"] for s in sm
                                               if not s["worked"] and
                                               s["confidence"] is not None) /
                                           max(1, sum(1 for s in sm if not s["worked"]
                                                      and s["confidence"] is not None)), 1)}
    return out


if __name__ == "__main__":
    run()
