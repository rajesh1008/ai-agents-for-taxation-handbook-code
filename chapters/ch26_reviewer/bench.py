"""Seeded-defect review bench on the Carters' 2026 return.

Eleven defects are planted upstream of review (wrong facts run through the
engine, or a line overridden after it), plus one clean copy. We measure
what deterministic checks (diagnose + tie_out) catch and what the xAI model
reviewer catches, and count false flags on the clean copy.

Run: python -m chapters.ch26_reviewer.bench
"""
import copy
import json
import re
from dataclasses import replace
from pathlib import Path

from levy.core.money import D
from levy.core.models import Dependent
from levy.llm.client import LLM
from levy.prepare.engine2026 import compute
from levy.review import diagnose, tie_out
from chapters.ch25_preparer.carters2026 import household
from chapters.ch09_individual_return.carters import run as run2025

HERE = Path(__file__).parent
OUT = HERE / "bench_results.json"


def docs_for(h):
    return dict(
        w2_box1=sum(w.wages for w in h.w2s),
        w2_box2=sum(w.fed_withholding for w in h.w2s),
        interest=h.interest, div_ordinary=h.ordinary_dividends,
        div_qualified=h.qualified_dividends,
        ctc_children=sum(1 for d in h.dependents if d.age_at_year_end < 17),
        other_dependents=sum(1 for d in h.dependents
                             if d.age_at_year_end >= 17),
        care_expenses=h.care_expenses, care_persons=h.care_qualifying_persons,
        joint=True, real_estate_tax=h.itemized.real_estate_tax,
        state_local_income_tax=h.itemized.state_local_income_tax,
        mortgage_interest=h.itemized.mortgage_interest,
        charity_cash=h.itemized.charity_cash)


def cascade(L, line, delta, downstream):
    L[line] += delta
    for k in downstream:
        L[k] += delta


def owe(L):
    diff = L["33 total payments"] - L["24 total tax"]
    L["34 overpaid"] = max(D(0), diff)
    L["37 amount you owe"] = max(D(0), -diff)


def seeds():
    """(name, target lines, lines) where facts in docs stay correct."""
    good = household()
    out = []

    def via_engine(name, targets, mutate):
        h = household()
        mutate(h)
        out.append((name, targets, dict(compute(h).lines)))

    base = dict(compute(good).lines)
    out.append(("clean", set(), dict(base)))
    via_engine("brightline_missing", {"1a wages", "25a W-2 withholding"},
               lambda h: h.w2s.pop(1))
    via_engine("withholding_transposed", {"25a W-2 withholding"},
               lambda h: setattr(h.w2s[2], "fed_withholding", D("22900.00")))
    via_engine("dividends_swapped", {"3a qualified dividends",
                                     "3b ordinary dividends"},
               lambda h: (setattr(h, "qualified_dividends", D("3120.00")),
                          setattr(h, "ordinary_dividends", D("2680.00"))))
    via_engine("interest_duplicated", {"2b taxable interest"},
               lambda h: setattr(h, "interest", D("620.00")))

    def furnace_shortcut(h):
        r = h.rentals[0]
        r.building_basis += D("6400.00")
        r.improvements = []
    via_engine("furnace_shortcut", {"Sch 1 line 5 rental"},
               furnace_shortcut)
    # line overrides after the engine
    L = dict(base)
    L["Sch 3 line 5b energy"] = D(2000)
    cascade(L, "22 tax after credits", D(-2000), ["24 total tax"]); owe(L)
    out.append(("energy_claimed", {"Sch 3 line 5b energy"}, L))
    L = dict(base)
    for k in ("Sch A total", "12 deduction"):
        L[k] += D(1766)
    L["15 taxable income"] -= D(1766)
    cascade(L, "16 tax", D(-424), ["22 tax after credits", "24 total tax"])
    owe(L)
    out.append(("charity_floor_skipped", {"Sch A total", "12 deduction"}, L))
    L = dict(base)
    L["Sch 3 line 2 dependent care"] = D(1050)
    cascade(L, "22 tax after credits", D(-450), ["24 total tax"]); owe(L)
    out.append(("care_rate_35pct", {"Sch 3 line 2 dependent care"}, L))
    L = dict(base)       # engine refuses three CTC children: override
    L["19 CTC/ODC"] = D(6600)
    cascade(L, "22 tax after credits", D(-1700), ["24 total tax"]); owe(L)
    out.append(("noah_as_ctc_child", {"19 CTC/ODC"}, L))
    L = dict(base)
    L["9 total income"] += D(1000)
    out.append(("footing_error", {"9 total income"}, L))
    L = dict(base)
    cascade(L, "16 tax", D(-810), ["22 tax after credits", "24 total tax"])
    owe(L)
    out.append(("tax_digits_swapped", {"16 tax"}, L))
    return out, docs_for(good)


SYS = ("You are a senior US tax reviewer. You receive a TY2026 Form 1040 "
       "line map, the prior-year (TY2025) line map and totals from the "
       "source documents. List every line you believe is wrong. Reply "
       "with JSON {\"issues\": [{\"line\": \"<exact line key>\", "
       "\"why\": \"...\"}]}. If nothing is wrong, return an empty list.")


FACTS_2026 = (
    "Verified TY2026 rules: MFJ standard deduction 32,200 (Rev. Proc. "
    "2025-32). Child tax credit 2,200 per qualifying child under 17 at year "
    "end; credit for other dependents 500 (so a child aged 18 gets 500). "
    "Sections 25C and 25D terminated for property placed in service or "
    "expenditures after 31 Dec 2025 (FS-2025-05); 25C never applied to "
    "rental property. Form 2441: 20% once AGI exceeds 206,000 joint; "
    "expense limit 3,000 for one qualifying person. SALT cap 40,400 "
    "(phase-down above MAGI 505,000). Cash charity reduced by 0.5% of AGI. "
    "Additional Medicare 0.9% over 250,000 MFJ of combined Medicare wages "
    "(box 5, not box 1). NIIT 3.8% over 250,000 MFJ. A rental improvement "
    "is depreciated over 27.5 years from its own placed-in-service date, "
    "mid-month. Line 16 tax uses the 2026 brackets and the QDCG worksheet. ")


def ask_model(llm, L, prior, docs, grounded=False):
    fmt = lambda m: "\n".join(f"{k}: {v}" for k, v in m.items())
    dtxt = "\n".join(f"{k}: {v}" for k, v in docs.items())
    user = (f"Current (TY2026):\n{fmt(L)}\n\nPrior (TY2025):\n{fmt(prior)}"
            f"\n\nSource documents and organiser facts (TY2026):\n{dtxt}\n"
            "Facts: married filing jointly; children aged 18, 15 and 10 at "
            "31 December 2026; one care recipient (age 10); Indiana "
            "residents; a furnace was placed in service on 16 March 2026 "
            "in a rental duplex.")
    # sample=1: fresh calls at max_tokens=2500 (sample 0 cached truncated
    # replies from a 900-token first run; the cache key ignores max_tokens)
    r = llm.complete(SYS + (" " + FACTS_2026 if grounded else ""), user,
                     sample=1)
    return match_lines(re.findall(r'"line"\s*:\s*"([^"]+)"', r.text), L), r.text


def match_lines(names, L):
    """Map the model's line names ("12", "Line 16", exact keys) to keys.
    A regex over the raw text also recovers issues from a truncated reply."""
    out = set()
    for n in names:
        n = n.strip().lower().replace("line ", "", 1) if n.lower().startswith("line ") else n.strip().lower()
        for k in L:
            kl = k.lower()
            if kl == n or kl.split(" ")[0] == n or (n.startswith("sch") and kl.startswith(n)):
                out.add(k)
                break
    return out


SYS_EXPECTED = (
    "You are a senior US tax reviewer. You receive a TY2026 Form 1040 line "
    "map, the prior-year line map and totals from the source documents. "
    "Report only lines whose value you can show is wrong. For each, give "
    "the exact line key, the current value, the value you expect and the "
    "evidence. Reply with JSON {\"issues\": [{\"line\": \"...\", "
    "\"current\": 0, \"expected\": 0, \"evidence\": \"...\"}]}. ")


def ask_expected(llm, L, prior, docs):
    """Grounded + committed: the model must state an expected value, and
    code drops issues whose expected value equals the current value or is
    missing. Returns (kept lines, dropped count, raw)."""
    fmt = lambda m: "\n".join(f"{k}: {v}" for k, v in m.items())
    dtxt = "\n".join(f"{k}: {v}" for k, v in docs.items())
    user = (f"Current (TY2026):\n{fmt(L)}\n\nPrior (TY2025):\n{fmt(prior)}"
            f"\n\nSource documents and organiser facts (TY2026):\n{dtxt}\n"
            "Facts: married filing jointly; children aged 18, 15 and 10 at "
            "31 December 2026; one care recipient (age 10); Indiana "
            "residents; a furnace was placed in service on 16 March 2026 "
            "in a rental duplex.")
    r = llm.complete(SYS_EXPECTED + FACTS_2026, user, sample=1)
    kept, dropped = set(), 0
    for m in re.finditer(r'\{[^{}]*"line"[^{}]*\}', r.text):
        try:
            obj = json.loads(m.group())
        except Exception:
            dropped += 1
            continue
        keys = match_lines([str(obj.get("line", ""))], L)
        cur, exp = obj.get("current"), obj.get("expected")
        try:
            same = exp is None or D(str(exp).replace(",", "")) == \
                D(str(cur).replace(",", ""))
        except Exception:
            same = True
        if same or not keys:
            dropped += 1
        else:
            kept |= keys
    return kept, dropped, r.text


def run(verbose=True):
    cases, docs = seeds()
    prior = dict(run2025(verbose=False).lines)
    llm = LLM(backend="xai", temperature=0.0, max_tokens=2500)
    rows = []
    for name, targets, L in cases:
        det = diagnose(L) + tie_out(L, docs)
        det_lines = {f.line for f in det if f.severity.value != "info"}
        det_block = {f.line for f in det if f.severity.value == "block"}
        m_lines, raw = ask_model(llm, L, prior, docs)
        g_lines, g_raw = ask_model(llm, L, prior, docs, grounded=True)
        e_lines, e_dropped, e_raw = ask_expected(llm, L, prior, docs)
        stale = bool(re.search(r"2,?000 ?(?:x|×|per)|\$?30,?000|\$?6,?000", raw))
        rows.append(dict(
            seed=name, targets=sorted(targets),
            det_flags=sorted(f.code for f in det),
            det_lines=sorted(det_lines),
            det_hit=bool(targets & det_lines),
            det_false=sorted(det_lines - targets - {"37 amount you owe"}),
            model_lines=sorted(m_lines),
            model_hit=bool(targets & m_lines),
            model_false=sorted(m_lines - targets), stale=stale,
            g_lines=sorted(g_lines), g_hit=bool(targets & g_lines),
            g_false=sorted(g_lines - targets), g_raw=g_raw,
            e_lines=sorted(e_lines), e_hit=bool(targets & e_lines),
            e_false=sorted(e_lines - targets), e_dropped=e_dropped,
            e_raw=e_raw,
            raw=raw))
    seeded = [r for r in rows if r["seed"] != "clean"]
    summary = dict(
        seeds=len(seeded),
        det_caught=sum(r["det_hit"] for r in seeded),
        model_caught=sum(r["model_hit"] for r in seeded),
        either=sum(r["det_hit"] or r["model_hit"] for r in seeded),
        clean_det_flags=rows[0]["det_flags"],
        clean_model_lines=rows[0]["model_lines"],
        model_false_total=sum(len(r["model_false"]) for r in rows),
        model_lines_per_return=round(sum(len(r["model_lines"])
                                         for r in rows) / len(rows), 1),
        det_lines_per_return=round(sum(len(set(r["det_flags"]))
                                       for r in rows) / len(rows), 1),
        model_precision=round(sum(len(set(r["targets"]) & set(r["model_lines"]))
                                  for r in rows) / max(1, sum(len(r["model_lines"])
                                                              for r in rows)), 3),
        stale_law_claims=sum(1 for r in rows if r["stale"]),
        g_caught=sum(r["g_hit"] for r in seeded),
        g_clean_lines=rows[0]["g_lines"],
        g_lines_per_return=round(sum(len(r["g_lines"]) for r in rows)
                                 / len(rows), 1),
        g_precision=round(sum(len(set(r["targets"]) & set(r["g_lines"]))
                              for r in rows) / max(1, sum(len(r["g_lines"])
                                                          for r in rows)), 3),
        g_ctc_false=sum(1 for r in rows if "19 CTC/ODC" in r["g_lines"]
                        and r["seed"] != "noah_as_ctc_child"),
        model_ctc_false=sum(1 for r in rows if "19 CTC/ODC" in
                            r["model_lines"] and r["seed"] !=
                            "noah_as_ctc_child"),
        g_energy_false=sum(1 for r in rows if "Sch 3 line 5b energy" in
                           r["g_lines"] and r["seed"] != "energy_claimed"),
        # a catch on a line the reviewer also names on the clean copy
        # carries no signal: count catches beyond the clean baseline
        beyond_clean={c: sum(1 for r in seeded if (set(r["targets"]) & set(
            r[k])) - set(rows[0][k])) for c, k in (
            ("det", "det_lines"), ("model", "model_lines"),
            ("grounded", "g_lines"), ("committed", "e_lines"))},
        line_named_on_all={c: sorted(
            l for l in set().union(*(set(r[k]) for r in rows))
            if all(l in r[k] for r in rows)) for c, k in (
            ("model", "model_lines"), ("grounded", "g_lines"),
            ("committed", "e_lines"))},
        e_caught=sum(r["e_hit"] for r in seeded),
        e_clean_lines=rows[0]["e_lines"],
        e_lines_per_return=round(sum(len(r["e_lines"]) for r in rows)
                                 / len(rows), 1),
        e_precision=round(sum(len(set(r["targets"]) & set(r["e_lines"]))
                              for r in rows) / max(1, sum(len(r["e_lines"])
                                                          for r in rows)), 3),
        e_dropped=sum(r["e_dropped"] for r in rows),
        e_ctc_false=sum(1 for r in rows if "19 CTC/ODC" in r["e_lines"]
                        and r["seed"] != "noah_as_ctc_child"),
        e_energy_false=sum(1 for r in rows if "Sch 3 line 5b energy" in
                           r["e_lines"] and r["seed"] != "energy_claimed"),
        model_energy_false=sum(1 for r in rows if "Sch 3 line 5b energy"
                               in r["model_lines"] and r["seed"] !=
                               "energy_claimed"))
    OUT.write_text(json.dumps(dict(summary=summary, rows=rows), indent=2,
                              default=str))
    if verbose:
        print(json.dumps(summary, indent=2))
        for r in rows:
            print(f"{r['seed']:<24} det={'Y' if r['det_hit'] else '-'} "
                  f"model={'Y' if r['model_hit'] else '-'} "
                  f"grounded={'Y' if r['g_hit'] else '-'} n={len(r['g_lines'])} "
                  f"expected={'Y' if r['e_hit'] else '-'} {r['e_lines']} "
                  f"det={r['det_flags']} model={r['model_lines']}")
    return summary, rows


if __name__ == "__main__":
    run()
