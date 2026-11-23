"""Experiment 3: generator-verifier loop on the research set (Chapter 36).

Chapter 29's fourteen questions, three samples each at 0.7, two
generators:
  closed  no authorities; the model cites from memory
  shown   the six BM25 paragraphs, each headed by its citation
Each draft runs through levy.verify.loop: resolve, quote, entail (v2
judge, as tested in Experiment 2), up to two revisions, then the gate.
Round 0 is the raw draft, so "raw" and "verified" come from the same
calls.

    python -m chapters.ch36_citations_verifiers.loop_exp
"""
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from levy.llm.client import LLM
from levy.research.verify import score_answer
from levy.verify import entail, loop
from levy.verify.registry import paragraphs
from chapters.ch29_research_planning.facts import FACTS
from chapters.ch29_research_planning.questions import Q
from chapters.ch29_research_planning.research_exp import contexts

HERE = Path(__file__).resolve().parent
SAMPLES = (0, 1, 2)
SYSTEM = ("You are a US federal tax research assistant at a CPA firm. Answer the "
          "question about the client's facts. Reply with one JSON object and nothing else.")
SPEC = ('Return {{"answer": "...", "claims": [{{"sentence": "one statement '
        'of law your answer relies on", "cite": "the full citation of the '
        'authority for that sentence", "quote": "words copied exactly from '
        'that authority"}}]}}. Give one to three claims. For a yes/no '
        'question the answer starts with "yes" or "no".')
CLOSED = "Facts: {facts}\n\nQuestion: {q}\n\n" + SPEC
SHOWN = ("Facts: {facts}\n\nAuthorities:\n{auth}\n\nQuestion: {q}\n\n" + SPEC +
         " Cite an authority above by the citation in its brackets.")
REVISE = ("{prompt}\n\nYour previous reply:\n{prev}\n\nA checker found these "
          "problems:\n{fb}\n\nRevise and return the same JSON. You may change "
          "a citation, drop a claim, or answer \"unknown\" if you cannot "
          "support an answer with authority the checker can verify.")


def prompts():
    corpus = paragraphs()
    ctx = contexts(corpus)
    out = {}
    for qid, q, *_ in Q:
        auth = "\n\n".join(f"[{corpus[i].cite}]\n{corpus[i].text}"
                           for i in ctx[qid]["retrieved"])
        out[qid] = {"closed": CLOSED.format(facts=FACTS, q=q),
                    "shown": SHOWN.format(facts=FACTS, auth=auth, q=q)}
    return out


def one(args):
    qid, cond, s, prompt = args
    gen = LLM(backend="xai", temperature=0.7, max_tokens=700)
    jl = LLM(backend="xai", temperature=0.7, max_tokens=300)
    tok = Counter()

    def generate(prev, fb):
        p = prompt if prev is None else REVISE.format(prompt=prompt,
                                                      prev=prev, fb=fb)
        r = gen.complete(SYSTEM, p, sample=s)
        tok["gen_in"] += r.input_tokens
        tok["gen_out"] += r.output_tokens
        return r.text

    def judge(claim, source):
        j = entail.judge(jl, claim, source, "v2", s)
        tok["judge_in"] += j["tokens"][0]
        tok["judge_out"] += j["tokens"][1]
        return j

    run = loop.run(generate, judge)
    return {"id": qid, "cond": cond, "sample": s, "rounds": run.rounds,
            "final": run.final, "abstained": run.abstained, "tokens": tok}


def run(verbose=True):
    ps = prompts()
    jobs = [(qid, c, s, ps[qid][c]) for qid, *_ in Q
            for c in ("closed", "shown") for s in SAMPLES]
    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(one, jobs))
    gold = {qid: (t, g) for qid, _q, t, g, _s in Q}
    for r in rows:
        t, g = gold[r["id"]]
        r["raw_right"] = score_answer(t, g, r["rounds"][0]["draft"]["answer"])
        r["final_right"] = (not r["abstained"]) and \
            score_answer(t, g, r["final"]["answer"])
    tok = Counter()
    for r in rows:
        tok.update(r.pop("tokens"))
    res = {"model": "grok-4.20-0309-non-reasoning", "rows": rows,
           "tokens": dict(tok), "summary": summary(rows)}
    (HERE / "loop_results.json").write_text(json.dumps(res, indent=1,
                                                        ensure_ascii=False))
    if verbose:
        print(json.dumps(res["summary"], indent=1), dict(tok))
    return res


def summary(rows):
    out = {}
    for cond in ("closed", "shown"):
        rs = [r for r in rows if r["cond"] == cond]
        raw = Counter(c["status"] for r in rs for c in r["rounds"][0]["checks"])
        raw_pass = sum(c["passed"] for r in rs for c in r["rounds"][0]["checks"])
        raw_quote = sum(c["quote_ok"] for r in rs
                        for c in r["rounds"][0]["checks"])
        out[cond] = {
            "runs": len(rs),
            "raw_right": sum(r["raw_right"] for r in rs),
            "raw_claims": sum(raw.values()),
            "raw_status": dict(raw),
            "raw_quote_ok": raw_quote,
            "raw_passed": raw_pass,
            "raw_runs_all_passed": sum(
                bool(r["rounds"][0]["checks"]) and
                all(c["passed"] for c in r["rounds"][0]["checks"]) for r in rs),
            "final_right": sum(r["final_right"] for r in rs),
            "final_abstained": sum(r["abstained"] for r in rs),
            "final_wrong": sum((not r["abstained"]) and not r["final_right"]
                               for r in rs),
            "final_claims": sum(len(r["final"]["claims"]) for r in rs),
            "rounds": dict(Counter(len(r["rounds"]) for r in rs)),
        }
    return out


if __name__ == "__main__":
    run()
