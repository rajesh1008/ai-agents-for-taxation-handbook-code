"""Research questions three ways: closed book, retrieved (BM25 top 6), oracle.

Closed: facts and question only; the model cites whatever it likes, in free text.
Retrieved: the six highest-scoring corpus paragraphs, cited by id, with a quote.
Oracle: the gold paragraphs first, filled to six with the retrieved ones, so a
miss is a reading error, not a retrieval error.
Temperature 0, one sample. Results -> research_results.json.

Run from code/:  python -m chapters.ch29_research_planning.research_exp
"""
import json
import re
from pathlib import Path

from levy.llm.client import LLM
from levy.research.authorities import load
from levy.research.verify import score_answer, check_cites
from levy.retrieval.bm25 import BM25
from .facts import FACTS
from .questions import Q

HERE = Path(__file__).resolve().parent
SYSTEM = ("You are a US federal tax research assistant at a CPA firm. Answer the "
          "question about the client's facts. Reply with one JSON object and nothing else.")
CLOSED = ('Facts: {facts}\n\nQuestion: {q}\n\nReturn {{"answer": "...", "authorities": '
          '["full citation", ...], "reason": "one sentence"}}. For a yes/no question the '
          'answer starts with "yes" or "no".')
GROUNDED = ('Facts: {facts}\n\nAuthorities:\n{auth}\n\nQuestion: {q}\n\nUse only the '
            'authorities above. Return {{"answer": "...", "cites": ["ID", ...], "quote": '
            '"words copied exactly from one cited authority", "reason": "one sentence"}}. '
            'For a yes/no question the answer starts with "yes" or "no". If the '
            'authorities do not answer the question, the answer is "unknown".')


def parse(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def contexts(corpus, k=6):
    ids = list(corpus)
    bm = BM25([corpus[i].cite + " " + corpus[i].text for i in ids])
    out = {}
    for qid, q, _t, _g, support in Q:
        top = [ids[i] for i, _ in bm.search(q, k)]
        oracle = list(support) + [i for i in top if i not in support]
        out[qid] = {"retrieved": top, "oracle": oracle[:max(k, len(support))]}
    return out


def run(verbose=True):
    corpus = load()
    ctx = contexts(corpus)
    llm = LLM(backend="xai", temperature=0.0, max_tokens=500)
    res = {"model": llm.model, "rows": [], "tokens": {"in": 0, "out": 0}}
    for qid, q, qtype, gold, support in Q:
        row = {"id": qid, "support": support, "retrieved_ids": ctx[qid]["retrieved"]}
        r = llm.complete(SYSTEM, CLOSED.format(facts=FACTS, q=q))
        res["tokens"]["in"] += r.input_tokens
        res["tokens"]["out"] += r.output_tokens
        j = parse(r.text)
        row["closed"] = {"answer": j.get("answer"), "authorities": j.get("authorities"),
                         "reason": j.get("reason"),
                         "right": score_answer(qtype, gold, j.get("answer"))}
        for cond in ("retrieved", "oracle"):
            ids = ctx[qid][cond]
            auth = "\n".join(f"[{i}] {corpus[i].cite}: {corpus[i].text}" for i in ids)
            r = llm.complete(SYSTEM, GROUNDED.format(facts=FACTS, auth=auth, q=q))
            res["tokens"]["in"] += r.input_tokens
            res["tokens"]["out"] += r.output_tokens
            j = parse(r.text)
            row[cond] = {"answer": j.get("answer"), "cites": j.get("cites"),
                         "quote": j.get("quote"), "reason": j.get("reason"),
                         "right": score_answer(qtype, gold, j.get("answer")),
                         **check_cites(j.get("cites"), j.get("quote"), ids, support,
                                       corpus)}
        res["rows"].append(row)
    summ = {}
    for cond in ("closed", "retrieved", "oracle"):
        rows = [r[cond] for r in res["rows"]]
        s = {"right": sum(r["right"] for r in rows)}
        if cond != "closed":
            for k in ("supports", "quote_ok", "all_provided"):
                s[k] = sum(r[k] for r in rows)
            s["right_and_supported"] = sum(r["right"] and r["supports"] and r["quote_ok"]
                                           for r in rows)
            s["unknown"] = sum(str(r["answer"]).lower().startswith("unknown")
                               for r in rows)
        summ[cond] = s
    res["summary"] = summ
    res["retrieval_recall_at_6"] = sum(any(s in r["retrieved_ids"] for s in r["support"])
                                       for r in res["rows"])
    (HERE / "research_results.json").write_text(json.dumps(res, indent=1,
                                                           ensure_ascii=False))
    if verbose:
        print(json.dumps(summ, indent=1), res["retrieval_recall_at_6"], res["tokens"])
        for r in res["rows"]:
            print(r["id"], *(f"{c}:{'R' if r[c]['right'] else 'w'}" for c in
                             ("closed", "retrieved", "oracle")),
                  "|", r["closed"]["answer"], "|", r["retrieved"]["answer"])
    return res


if __name__ == "__main__":
    run()
