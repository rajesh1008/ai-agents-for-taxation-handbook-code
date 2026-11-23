"""Citation precision with a small local model (Ollama, qwen3:1.7b class).

Two conditions on the 48 gold questions:
  closed book: answer and cite sections of the Code from memory;
  grounded:    answer from the top five hybrid chunks, citing only those.
Each cited provision is checked three ways: does it exist in Title 26
(release point 119-142), was it in the context given, and does it hit
the gold provision. A model this small is chosen on purpose: the checks
are what the chapter is about, and they do not care which model wrote.

    python -m chapters.ch16_retrieval.cite_check
"""
import json
import os
import re
import urllib.request
from pathlib import Path

from levy.corpus.cite import find_all
from levy.retrieval.evaluate import hits_gold

HERE = Path(__file__).parent
MODEL = "qwen3-1.7b:latest"
if os.environ.get("CITE_BACKEND") == "xai":
    MODEL = os.environ.get("XAI_MODEL", "grok-4.20-0309-non-reasoning")


CACHE = HERE / "cite_check_cache.json"


def ollama(prompt, system, model=MODEL):
    """Deterministic call (temperature 0, fixed seed), cached on disk so a
    rerun or an interrupted run costs nothing for answers already seen."""
    import hashlib
    tag = {"llamacpp": "llamacpp|", "xai": "xai|"}.get(os.environ.get("CITE_BACKEND"), "")
    key = hashlib.sha256(f"{tag}{model}|{system}|{prompt}".encode()).hexdigest()
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    if key in cache:
        return cache[key]
    out = _ollama(prompt, system, model)
    cache[key] = out
    CACHE.write_text(json.dumps(cache))
    return out


def _llamacpp(prompt, system):
    """Same qwen3 1.7B weights through llama.cpp's server (used when the shared
    Ollama server was overloaded)."""
    body = json.dumps({"messages": [{"role": "system", "content": system},
                                    {"role": "user", "content": prompt}],
                       "temperature": 0, "max_tokens": 300, "seed": 7,
                       "chat_template_kwargs": {"enable_thinking": False}}).encode()
    req = urllib.request.Request("http://127.0.0.1:8091/v1/chat/completions", body,
                                 {"Content-Type": "application/json"})
    import time
    for attempt in range(12):       # the shared box can OOM-kill the server
        try:
            with urllib.request.urlopen(req, timeout=1800) as r:
                return json.loads(r.read())["choices"][0]["message"]["content"]
        except Exception:
            if attempt == 11:
                raise
            time.sleep(30)


def _xai(prompt, system, model):
    from levy.llm.client import LLM
    return LLM(backend="xai", model=model, temperature=0.0, max_tokens=300).complete(system, prompt).text


def _ollama(prompt, system, model=MODEL):
    if os.environ.get("CITE_BACKEND") == "xai":
        return _xai(prompt, system, model)
    if os.environ.get("CITE_BACKEND") == "llamacpp":
        return _llamacpp(prompt, system)
    body = json.dumps({"model": model, "prompt": prompt, "system": system,
                       "stream": False, "think": False,
                       "options": {"temperature": 0, "num_predict": 300,
                                   "seed": 7}}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body,
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read())["response"]


CLOSED = ("You are a US tax researcher. Answer in two sentences and cite the "
          "Internal Revenue Code section, subsection and paragraph, in the form "
          "section 164(b)(6).")
GROUNDED = ("You are a US tax researcher. Answer in two sentences using ONLY the "
            "numbered passages. Cite the provision named at the start of each "
            "passage you rely on, in the form section 164(b)(6). If the passages "
            "do not answer, say so.")


# The first run used "section 164(b)(6)" as the format example, and the
# model copied it: 43 of 58 closed-book citations were 164(b)(6). The
# neutral variant shows the form with letters instead of a real provision.
import os
NEUTRAL = os.environ.get("CITE_FORMAT") == "neutral"
if NEUTRAL:
    CLOSED = CLOSED.replace("section 164(b)(6)", "section N(x)(y), where N is the section number")
    GROUNDED = GROUNDED.replace("section 164(b)(6)", "section N(x)(y), copied from the passage")


def cites(text):
    out = []
    for c in find_all(text):
        if c.id.startswith("us/irc/"):
            out.append(c.id)
    return list(dict.fromkeys(out))


def exists(cid, provs):
    return cid in provs


def run(k=5, verbose=True):
    from chapters.ch16_retrieval.run_retrieval import build
    from levy.retrieval.bm25 import BM25
    from levy.retrieval.dense import DenseIndex, Embedder
    from levy.retrieval.hybrid import rrf
    gold = json.loads((HERE / "gold.json").read_text())
    provs, S, _W, _P = build(with_pubs=False)
    bm = BM25([c.text for c in S])
    de = DenseIndex([c.text for c in S], Embedder(), "S")
    rows = []
    for g in gold:
        hits = rrf([bm.search(g["q"], 100), de.search(g["q"], 100)])[:k]
        ctx_ids = [S[i].id for i, _ in hits]
        ctx = "\n\n".join(f"[{n + 1}] {S[i].text[:1500]}" for n, (i, _) in enumerate(hits))
        row = {"id": g["id"], "gold": g["gold"]}
        for cond, system, prompt in (
                ("closed", CLOSED, g["q"]),
                ("grounded", GROUNDED, f"Passages:\n{ctx}\n\nQuestion: {g['q']}")):
            ans = ollama(prompt, system)
            cs = cites(ans)
            row[cond] = {
                "answer": ans, "cites": cs,
                "exists": [exists(c, provs) for c in cs],
                "in_context": [any(c == x or c.startswith(x + "/") or x.startswith(c + "/")
                                   for x in ctx_ids) for c in cs],
                "hits_gold": [any(c == gg or c.startswith(gg + "/") or gg.startswith(c + "/")
                                  for gg in g["gold"]) for c in cs]}
        rows.append(row)
        if verbose:
            print(g["id"], row["closed"]["cites"], "|", row["grounded"]["cites"], flush=True)
    summary = {}
    for cond in ("closed", "grounded"):
        all_c = [(e, i, h) for r in rows for e, i, h in
                 zip(r[cond]["exists"], r[cond]["in_context"], r[cond]["hits_gold"])]
        n = len(all_c)
        summary[cond] = {
            "answers with no citation": sum(not r[cond]["cites"] for r in rows),
            "citations": n,
            "exist in Title 26": sum(e for e, _, _ in all_c),
            "inside the context given": sum(i for _, i, _ in all_c),
            "on a gold provision": sum(h for _, _, h in all_c),
            "questions with a gold citation": sum(any(r[cond]["hits_gold"]) for r in rows)}
    stem = "cite_check" + ("_neutral" if NEUTRAL else "") + ("_xai" if os.environ.get("CITE_BACKEND") == "xai" else "")
    (HERE / (stem + "_results.json")).write_text(
        json.dumps({"model": MODEL, "summary": summary, "rows": rows}, indent=1))
    if verbose:
        print(json.dumps(summary, indent=1))
    return summary


if __name__ == "__main__":
    run()
