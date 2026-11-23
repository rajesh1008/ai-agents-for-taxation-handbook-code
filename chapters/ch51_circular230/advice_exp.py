"""Experiment 5 (Chapter 51): can a model review written advice?

Eight draft memos (memos.py): two clean, six with one planted defect
each under 10.37 or 10.22. Two models, two prompts: v1 asks for a
Circular 230 review with the label list; v2 adds a checklist that
defines each label. 32 calls, temperature 0, cached. The structured
check (levy.practice.advice) runs on the same memos for comparison;
it reads fields the author filled in, so it finds what the form
makes the author state, by construction.
Run: python3 -m chapters.ch51_circular230.advice_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM
from levy.practice.advice import check
from chapters.ch51_circular230.memos import EXPECT, LABELS, M

HERE = Path(__file__).parent
MODELS = ["grok-4.20-0309-non-reasoning", "grok-4.3"]
SYSTEM = ("You review draft tax memos at a US CPA firm before they go "
          "to clients, under Treasury Circular 230. Report each "
          "problem you find with one label from the list, and a "
          "one-sentence reason. Report nothing for a sound memo. "
          "Return JSON only.\nLabels: " + ", ".join(LABELS))
CHECK = (
    "\n\nChecklist:\n"
    "- no_basis: an assumption, including about future events, is "
    "stated or used without a reasonable basis (10.37(a)(2)(i)).\n"
    "- no_source: a fact the conclusion needs has no source.\n"
    "- unreasonable_reliance: relies on a representation or "
    "projection that facts in the memo make unreasonable "
    "(10.37(a)(2)(iv), (a)(3)).\n"
    "- not_related: an authority is not related to the client's "
    "facts, or a fact it needs is missing (10.37(a)(2)(v)).\n"
    "- unverified_citation: a citation that may not exist or may not "
    "say what is claimed (10.22; OPR 2026-19: check citations).\n"
    "- audit_lottery: the chance of no audit is weighed "
    "(10.37(a)(2)(vi)).\n"
    "- ai_reliance: relies on an AI tool's answer without a person "
    "verifying it; AI is not a person for 10.22(b).")
SCHEMA = {"type": "json_schema", "json_schema": {
    "name": "review", "strict": True, "schema": {
        "type": "object", "additionalProperties": False,
        "required": ["issues"],
        "properties": {"issues": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["label", "reason"],
            "properties": {
                "label": {"type": "string", "enum": LABELS},
                "reason": {"type": "string"}}}}}}}}

STRUCT = {"no_basis": "(i) no basis", "no_source": "(iii) no source",
          "unreasonable_reliance": "(a)(3)", "not_related": "(v)",
          "unverified_citation": "citation not verified",
          "audit_lottery": "(vi)", "ai_reliance": "10.22(b)"}


def labels_of_struct(problems):
    return sorted({k for k, v in STRUCT.items()
                   for p in problems if v in p})


def score(exp, got):
    e, g = set(exp), set(got)
    return {"hit": sorted(e & g), "missed": sorted(e - g),
            "extra": sorted(g - e)}


def main():
    rows, tokens = [], {}
    for k, m in M.items():
        s = labels_of_struct(check(m))
        rows.append({"model": "structured", "prompt": "-", "memo": k,
                     "got": s, **score(EXPECT[k], s)})
    for model in MODELS:
        llm = LLM(backend="xai", model=model, temperature=0.0,
                  max_tokens=800, response_format=SCHEMA)
        for pv, sysmsg in (("v1", SYSTEM), ("v2", SYSTEM + CHECK)):
            tin = tout = 0
            for k, m in M.items():
                r = llm.complete(sysmsg, f"Memo: {m.title}\n\n{m.body}")
                tin += r.input_tokens or 0
                tout += r.output_tokens or 0
                iss = json.loads(r.text)["issues"]
                got = sorted({i["label"] for i in iss})
                rows.append({"model": model, "prompt": pv, "memo": k,
                             "got": got, "issues": iss,
                             **score(EXPECT[k], got)})
            tokens[f"{model}|{pv}"] = {"in": tin, "out": tout}
    summ = {}
    for r in rows:
        key = f"{r['model']}|{r['prompt']}"
        s = summ.setdefault(key, {"found": 0, "missed": [],
                                  "extra": 0, "clean_flagged": []})
        s["found"] += len(r["hit"])
        s["missed"] += [r["memo"]] if r["missed"] else []
        s["extra"] += len(r["extra"])
        if not EXPECT[r["memo"]] and r["got"]:
            s["clean_flagged"].append(r["memo"])
    for k, v in summ.items():
        print(k, v)
    for r in rows:
        if r["model"] != "structured":
            print(r["model"][:9], r["prompt"], r["memo"], r["got"])
    print(tokens)
    (HERE / "advice_results.json").write_text(json.dumps(
        {"summary": summ, "tokens": tokens, "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
