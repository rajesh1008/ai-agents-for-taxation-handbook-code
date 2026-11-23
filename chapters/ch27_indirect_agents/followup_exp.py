"""Model-drafted supplier follow-ups, checked before a person sends
them. Two suppliers from the February 2027 reconciliation, five
drafts each (temperature 0.7, samples 0-4, cached).
Run from code/:  python -m chapters.ch27_indirect_agents.followup_exp
"""
import json
from pathlib import Path

from levy.llm.client import LLM
from levy.indirect.followup import check, template
from chapters.ch27_indirect_agents import northbridge_feb as nf

HERE = Path(__file__).parent
OUT = HERE / "followup_results.json"
SYS = ("You draft short, polite emails from Northbridge India's "
       "accounts payable team to suppliers about GST credit. Use only "
       "the facts given. Plain text, no subject line.")


def facts():
    b = {i.number: i for i in nf.BOOKS}
    g = {i.number: i for i in nf.GSTR2B}
    tf, k = b["TF/2371"], b["K-58102"]
    return [
        dict(kind="MISMATCH", number=tf.number,
             date=tf.date.isoformat(), supplier=nf.SUPPLIER[nf.S2],
             gstin=nf.S2, our_taxable=tf.taxable, our_tax=tf.tax,
             their_taxable=g["TF/2371"].taxable,
             their_tax=g["TF/2371"].tax),
        dict(kind="MISSING_IN_2B", number=k.number,
             date=k.date.isoformat(), supplier=nf.SUPPLIER[nf.S4],
             gstin=nf.S4, our_taxable=k.taxable, our_tax=k.tax)]


ASK_V2 = ("\nName the supplier's GSTIN and the invoice number, and "
          "ask the supplier to correct or report the invoice in its "
          "GSTR-1 so the credit appears in our GSTR-2B.")


def run(verbose=True):
    llm = LLM(backend="xai", temperature=0.7, max_tokens=400)
    rows, tok = [], {"in": 0, "out": 0}
    for f in facts():
        shown = {k: str(v) for k, v in f.items()}
        tmpl = template(f)
        for prompt_v, extra in (("v1", ""), ("v2", ASK_V2)):
            for s in range(5):
                r = llm.complete(SYS, "Facts:\n" + json.dumps(shown)
                                 + "\nAsk the supplier to fix this."
                                 + extra, sample=s)
                tok["in"] += r.input_tokens
                tok["out"] += r.output_tokens
                rows.append({"invoice": f["number"], "sample": s,
                             "prompt": prompt_v,
                             "issues": check(r.text, f),
                             "draft": r.text})
        rows.append({"invoice": f["number"], "sample": "template",
                     "issues": check(tmpl, f), "draft": tmpl})
    summ = {}
    for v in ("v1", "v2"):
        mr = [r for r in rows if r.get("prompt") == v]
        summ[v] = {"drafts": len(mr),
                   "passed": sum(not r["issues"] for r in mr),
                   "unsupported_tokens": sorted({
                       i for r in mr for i in r["issues"]
                       if i.startswith("unsupported")}),
                   "issues": sorted({i for r in mr
                                     for i in r["issues"]})}
    summ.update({
            "templates_passed": sum(not r["issues"] for r in rows
                                    if r["sample"] == "template")})
    out = {"model": llm.model, "summary": summ, "tokens": tok,
           "rows": rows}
    OUT.write_text(json.dumps(out, indent=1))
    if verbose:
        for r in rows:
            print(r["invoice"], r.get("prompt", ""), r["sample"],
                  r["issues"])
        print(summ, tok)
    return out


if __name__ == "__main__":
    run()
