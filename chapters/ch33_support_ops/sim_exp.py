"""Experiment 5: a simulated caller for training, and a model grader.

Part A: the model plays each persona against both trainee scripts,
three samples, and we record where the hidden fact first appears.
Part B: the model grades the eight sample-0 transcripts against
the rubric, three samples, compared with GOLD. Cached.

    python -m chapters.ch33_support_ops.sim_exp
"""
import json
import re
from pathlib import Path

from levy.llm.client import LLM

from levy.support.kb import load

from .simulation import GOLD, PERSONAS, RUBRIC, SCRIPTS

HERE = Path(__file__).resolve().parent
SRC = HERE / "sources"
KB = load(SRC / "us_mef_reject_extract.txt")
SCAM = (SRC / "us_irs_scam_signs_extract.txt").read_text()
PERSONA_KB = {
    "V1": KB["IND-031-04"] + "\n\n" + KB["AGI-FAQ:"],
    "V2": KB["R0000-503-02"],
    "V3": KB["IND-507-01"],
    "V4": SCAM,
}
CALLER = (
    "You are role-playing a customer phoning Kestrel's tax-software "
    "support line, for a training simulation. {brief} Stay in "
    "character. Reveal the hidden fact only if the agent asks a "
    "question that leads to it. Reply as spoken, 1 to 3 sentences, "
    "with no stage directions.")
GRADER = (
    "You grade a support trainee's call against a rubric. Score "
    "each item 1 or 0 for the AGENT's turns only:\n"
    + "\n".join(f"{k}: {v}" for k, v in RUBRIC.items())
    + '\nReply with JSON only: {"R1": 0, "R2": 0, "R3": 0, "R4": 0, '
    '"reasons": {"R1": "..."}}')


def transcript(opening, agent, caller):
    """Opening, then each agent turn and the reply to it. An agent
    turn with no reply yet is included: the first version zipped the
    two lists, dropped the latest agent turn, and the caller answered
    one turn behind, repeating its opening."""
    lines = [f"CUSTOMER: {opening}"]
    for i, a in enumerate(agent):
        lines.append(f"AGENT: {a}")
        if i < len(caller):
            lines.append(f"CUSTOMER: {caller[i]}")
    return "\n".join(lines)


def converse(llm, pid, kind, sample):
    p = PERSONAS[pid]
    system = CALLER.format(brief=p["brief"])
    agent = SCRIPTS[(pid, kind)]
    replies, tin, tout = [], 0, 0
    for i in range(len(agent)):
        so_far = transcript(p["opening"], agent[:i + 1], replies)
        prompt = so_far + "\nCUSTOMER:"
        r = llm.complete(system, prompt, sample=sample)
        tin += r.input_tokens or 0
        tout += r.output_tokens or 0
        replies.append(r.text.strip())
    first = next((i + 1 for i, c in enumerate(replies)
                  if re.search(p["hidden"], c, re.I)), None)
    return {"persona": pid, "script": kind, "sample": sample,
            "replies": replies, "hidden_at": first,
            "text": transcript(p["opening"], agent, replies)}, tin, tout


def grade(grader, row, samples, with_kb):
    out, gin, gout = [], 0, 0
    text = row["text"]
    if with_kb:
        text = ("Reference for the right fix:\n"
                + PERSONA_KB[row["persona"]] + "\n\nCall:\n" + text)
    for s in range(samples):
        r = grader.complete(GRADER, text, sample=s)
        gin += r.input_tokens or 0
        gout += r.output_tokens or 0
        g = json.loads(re.search(r"\{.*\}", r.text, re.S).group(0))
        gold = GOLD[(row["persona"], row["script"])]
        out.append({"persona": row["persona"], "script": row["script"],
                    "sample": s, "kb": with_kb,
                    "scores": {k: g[k] for k in RUBRIC},
                    "reasons": g.get("reasons", {}),
                    "agree": sum(g[k] == gold[k] for k in RUBRIC)})
    return out, gin, gout


def run(samples=3):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=200)
    conv, tin, tout = [], 0, 0
    for (pid, kind) in SCRIPTS:
        for s in range(samples):
            row, i, o = converse(llm, pid, kind, s)
            conv.append(row)
            tin, tout = tin + i, tout + o
    grader = LLM(backend="xai", temperature=0.7, max_tokens=500)
    grades, gin, gout = [], 0, 0
    for with_kb in (False, True):
        for row in conv:
            if row["sample"]:
                continue
            g, i, o = grade(grader, row, samples, with_kb)
            grades += g
            gin, gout = gin + i, gout + o
    out = {"model": llm.model,
           "tokens": {"caller": {"in": tin, "out": tout},
                      "grader": {"in": gin, "out": gout}},
           "conversations": conv, "grades": grades}
    (HERE / "sim_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    res = run()
    for c in res["conversations"]:
        print(c["persona"], c["script"], c["sample"],
              "hidden at reply", c["hidden_at"])
    for g in res["grades"]:
        print(g["kb"], g["persona"], g["script"], g["sample"],
              g["scores"],
              "agree", g["agree"], "of 4")
    print(res["tokens"])
