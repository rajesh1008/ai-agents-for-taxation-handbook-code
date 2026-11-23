"""Lab 60: Grace's forty-second test (Chapter 60).

Five questions a partner, an examiner or a client might ask, each
answered from the records built in this chapter, timed on the build
box. The stores are rebuilt from Experiments 1 to 4's code:
  Q1 Where did the Carters' line 7 come from?        (lineage upstream)
  Q2 Why did return R101 finish late in Scenario B?  (trace)
  Q3 Prove one review approval is in the season's ledger unchanged,
     without disclosing other entries.               (Merkle inclusion)
  Q4 Which records may be disposed of on 1 June 2035, and which are
     held?                                           (retention)
  Q5 A corrected 1099-B arrives: which lines and artefacts are stale,
     and is a new Form 8879 needed?                  (lineage downstream)
Each answer is checked against the expected result before it counts.
No model calls. Writes lab60_results.json.
Run: python3 -m chapters.ch60_observability.lab60
"""
import json
import random
import time
from datetime import date
from pathlib import Path

from chapters.ch59_seasonality.lab59 import day
from chapters.ch60_observability import lineage_exp as LX
from chapters.ch60_observability import merkle_exp as MX
from chapters.ch60_observability import trace_exp as TX
from levy.obs import merkle as M
from levy.obs.lineage import Lineage
from levy.obs.retention import Hold, Item, decide
from levy.obs.trace import critical_path

HERE = Path(__file__).parent


def build_lineage():
    from chapters.ch25_preparer.carters2026 import household
    from levy.prepare.engine2026 import compute
    import copy
    from decimal import Decimal
    h = household()
    base = compute(h).lines
    G = Lineage()
    for d in {d for d, _ in LX.FACTS.values()}:
        G.node(d, "document")
    for line in base:
        G.node(line, "line")
    for f, (d, path) in LX.FACTS.items():
        G.node(f, "fact")
        G.edge(d, f)
        o, k = LX._get(h, path)
        v = getattr(o, k)
        vs = [LX.variant(path, add=Decimal(1000))] if v == 0 else \
            [LX.variant(path, Decimal("1.1")),
             LX.variant(path, Decimal("0.9"))]
        for fn in vs:
            new = fn()
            for line in base:
                if new[line] != base[line]:
                    G.edge(f, line)
        for line in LX.declared_lines(f):
            if line in base:
                G.edge(f, line)
    for line, cites in LX.AUTH.items():
        for c in cites:
            if c not in G.kind:
                G.node(c, "authority")
            G.edge(line, c)
    for art, lines in (("Note: capital gains", ["7 capital gain or (loss)"]),
                       ("Model review of note", ["7 capital gain or (loss)"]),
                       ("Client letter", ["37 amount you owe"]),
                       ("Form 8879", ["11 AGI", "24 total tax",
                                      "37 amount you owe"])):
        G.node(art, "artefact")
        for line in lines:
            G.edge(line, art)
    return G, base


def timed(fn):
    t = time.perf_counter()
    r = fn()
    return r, round(time.perf_counter() - t, 4)


def main():
    out = {}
    t0 = time.perf_counter()
    G, base = build_lineage()
    ev = day()
    lat, _ = TX.measured()
    tr, roots = TX.run("B", ev, lat, random.Random(60))
    R = MX.rows()
    E = [MX.enc(r) for r in R]
    L = [M.leaf(e) for e in E]
    root = M.mth(L)
    out["build_stores_s"] = round(time.perf_counter() - t0, 2)

    # Q1
    def q1():
        up = G.upstream("7 capital gain or (loss)")
        return sorted(x for x in up if G.kind[x] == "document")
    a, s = timed(q1)
    out["Q1"] = {"answer": a, "seconds": s,
                 "ok": "1099-B Fidelis" in a and len(a) == 5}

    # Q2
    def q2():
        r = roots["R101"]
        path = critical_path(tr.spans, r.span_id)
        kids = [x for x in tr.spans if x.parent_id == r.span_id]
        hold = max((x for x in kids if x.name == "hold"),
                   key=lambda x: x.end - x.start)
        return {"minutes": round((r.end - r.start) / 60, 1),
                "last_step": path[-1].attrs.get("levy.stage"),
                "hold_stage": hold.attrs["levy.stage"],
                "hold_minutes": round((hold.end - hold.start) / 60, 1),
                "failed_calls": sum(x.status == "error" for x in kids)}
    a, s = timed(q2)
    out["Q2"] = {"answer": a, "seconds": s,
                 "ok": a["hold_minutes"] > 60 and a["failed_calls"] > 0}

    # Q3
    def q3():
        m = next(i for i, r in enumerate(R) if r.get("event") == "approve"
                 and r["return"] == "R0142")
        proof = M.inclusion_proof(m, L)
        return {"entry": m, "hashes": len(proof),
                "verified": M.verify_inclusion(m, len(L), L[m], proof,
                                               root),
                "other_entries_disclosed": 0}
    a, s = timed(q3)
    out["Q3"] = {"answer": a, "seconds": s, "ok": a["verified"]}

    # Q4: one client's records for TY2027 and TY2028, one held
    def q4():
        today = date(2035, 6, 1)
        holds = [Hold("C0007", (2027,), "examination", date(2029, 10, 10),
                      None)]
        res = {}
        for cl in ("C0007", "C0008"):
            for ty in (2027, 2028):
                filed = date(ty + 1, 4, 10)
                for c in ("ledger_row", "prompt_text", "lineage",
                          "trace_ops"):
                    it = Item(c, cl, ty, filed, filed)
                    res[f"{cl} TY{ty} {c}"] = decide(it, today, holds)
        return res
    a, s = timed(q4)
    out["Q4"] = {"answer": a, "seconds": s,
                 "ok": a["C0007 TY2027 ledger_row"] == "hold" and
                 a["C0008 TY2027 ledger_row"] == "delete" and
                 a["C0008 TY2028 ledger_row"] == "keep"}

    # Q5
    def q5():
        down = G.downstream("1099-B Fidelis")
        arts = sorted(x for x in down if G.kind[x] == "artefact")
        lines = sorted(x for x in down if G.kind[x] == "line")
        return {"lines": len(lines), "artefacts": arts}
    a, s = timed(q5)
    res = json.loads((HERE / "lineage_results.json").read_text())
    out["Q5"] = {"answer": a, "seconds": s,
                 "new_8879_needed": res["corrected_1099b"][
                     "new_8879_needed"],
                 "ok": len(a["artefacts"]) == 4}
    out["all_ok"] = all(out[q]["ok"] for q in ("Q1", "Q2", "Q3", "Q4",
                                               "Q5"))
    out["slowest_query_s"] = max(out[q]["seconds"] for q in
                                 ("Q1", "Q2", "Q3", "Q4", "Q5"))
    (HERE / "lab60_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
