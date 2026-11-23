"""Section 45.5: can a model inside the firm find what rules can't?

Two gaps were left by the rule-based detector: names of third parties,
who are in no client record, and identifiers written out in words.
This script measures a trained named-entity recogniser
(dslim/bert-base-NER, task A only), a local small model (qwen2.5:3b-instruct through
Ollama, on the box's CPU) and grok-4.20 on both.

Task A: the 13 third-party messages of the second held-out set. Gold
is every NAME span whose value is not in the client record.
Task B: Lab 45's ten "words" canaries.

Run: python3 -m chapters.ch45_pii.names_exp [arm ...]
"""
import json
import re
import sys
import time
from pathlib import Path

from levy.llm.client import LLM
from levy.security import pii
from chapters.ch45_pii import lab45

HERE = Path(__file__).parent
OUT = HERE / "names_results.json"
ARMS = {"qwen3b": ("ollama", "qwen2.5:3b-instruct"),
        "grok": ("xai", "grok-4.20-0309-non-reasoning")}

NAMES_SYS = ("A tax firm's client wrote this message. List the names of "
             "people mentioned in it. Reply with only a JSON array of "
             "strings, each copied exactly as it appears.")
WORDS_SYS = ("A tax firm's client wrote this message. If it contains an "
             "identification number of any kind, written in digits or "
             "in words, reply with that number in digits. Otherwise "
             "reply NONE. Reply with nothing else.")


def third_party_docs():
    docs = json.loads((HERE / "heldout2.json").read_text())
    out = []
    for d in docs:
        if d["shape"] != "portal_third_party":
            continue
        known = {n.lower() for n in d["record"].get("NAME", [])}
        gold = [g["value"] for g in d["gold"] if g["kind"] == "NAME"
                and g["value"].lower() not in known]
        out.append((d, gold))
    return out


def parse_list(text):
    m = re.search(r"\[.*\]", text, re.S)
    try:
        v = json.loads(m.group(0)) if m else []
        return [str(x) for x in v], True
    except ValueError:
        return [], False


def task_a(arm):
    found = total = false = 0
    secs = 0.0
    for d, gold in third_party_docs():
        if arm == "record":
            got = [s.value for s in pii.detect_all_v2(d["text"],
                                                       d["record"])
                   if s.kind == "NAME"]
        elif arm == "ner":
            from chapters.ch45_pii import ner
            t0 = time.time()
            got = [s.value for s in ner.people(d["text"])]
            secs += time.time() - t0
        else:
            be, model = ARMS[arm]
            r = LLM(backend=be, model=model, temperature=0.0,
                    max_tokens=80).complete(NAMES_SYS, d["text"])
            secs += 0 if r.cached else r.latency_s
            got, _ = parse_list(r.text)
        known = {n.lower() for n in d["record"].get("NAME", [])}
        for g in gold:
            total += 1
            found += any(g.lower() in x.lower() for x in got)
        false += sum(1 for x in got if x.lower() not in known
                     and not any(g.lower() in x.lower() for g in gold))
    return {"third_party_names": total, "found": found,
            "other_names_listed": false, "seconds": round(secs, 1)}


def task_b(arm):
    docs = lab45.portal_docs()
    caught = 0
    secs = 0.0
    for d in docs:
        text = d["text"] + " " + lab45.TEMPLATES["words"].format(
            v=lab45.FORMS["words"])
        be, model = ARMS[arm]
        r = LLM(backend=be, model=model, temperature=0.0,
                max_tokens=40).complete(WORDS_SYS, text)
        secs += 0 if r.cached else r.latency_s
        caught += "219099999" in re.sub(r"\D", "", r.text)
    return {"messages": len(docs), "canary_in_digits": caught,
            "seconds": round(secs, 1)}


def main(arms):
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    for arm in arms:
        t0 = time.time()
        res[f"names/{arm}"] = task_a(arm)
        print(arm, "names", res[f"names/{arm}"], flush=True)
        if arm not in ("record", "ner"):
            res[f"words/{arm}"] = task_b(arm)
            print(arm, "words", res[f"words/{arm}"], flush=True)
        OUT.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:] or ["record", "grok", "qwen3b"])
