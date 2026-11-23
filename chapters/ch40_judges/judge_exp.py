"""Chapter 40 experiments. Cached; LEVY_BACKEND=replay forbids calls.
Run: python3 -m chapters.ch40_judges.judge_exp

1. Explanation judge, with and without a reference, on 222 items.
2. Biases: padding and an authority line added to the 141 wrong items.
3. Position: 58 pairs (correct vs wrong), judged in both orders.
4. Model change: the reference judge on a second model.
5. Correcting a judged failure rate (Rogan-Gladen with bootstrap).
6. Harder errors: 29 sentences wrong only given the client's figures,
   with a code check for named tax rates.
7. Reading the judges' WHY lines: grounded or not, and the hand
   adjudication of every original the judges failed.
"""
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from levy.evals.agreement import kappa
from levy.evals.judge_stats import bootstrap, sens_spec
from chapters.ch40_judges import data
from chapters.ch40_judges.adjudication import ADJ, ADJ_DEFINITION
from chapters.ch40_judges.codecheck import grounded_why, rate_claim, why
from chapters.ch40_judges.judge import (BASE, DEFINITIONS, REFERENCE,
                                        config, judge, pair)

HERE = Path(__file__).parent
SECOND = "grok-4.3"
TOK = [0, 0, 0]
SEEN = set()


def run(items, system, model=None, tag="j"):
    out = {}
    for it in items:
        kw = {"model": model} if model else {}
        v, a, b, _ = judge(it, system, tag=tag, **kw)
        key = (it["id"], system, model, tag)
        if key not in SEEN:
            SEEN.add(key)
            TOK[0] += a
            TOK[1] += b
            TOK[2] += 1
        out[it["id"]] = v
    return out


def score(items, got):
    by = defaultdict(lambda: [0, 0])
    for it in items:
        v = got[it["id"]]
        by[it["kind"]][0] += int(v is True)
        by[it["kind"]][1] += 1
    g = [it["wrong"] for it in items if got[it["id"]] is not None]
    p = [got[it["id"]] for it in items if got[it["id"]] is not None]
    s, sp = sens_spec(g, p)
    return {"called_fail_by_kind": {k: f"{a}/{n}" for k, (a, n)
                                    in sorted(by.items())},
            "sensitivity": round(s, 3), "specificity": round(sp, 3),
            "unparsed": sum(got[i["id"]] is None for i in items)}


def main():
    items = data.items()
    res = {"n": len(items),
           "kinds": dict(Counter(i["kind"] for i in items))}
    noref = run(items, BASE, tag="noref")
    ref = run(items, BASE + REFERENCE, tag="ref")
    res["no_reference"] = score(items, noref)
    res["reference"] = score(items, ref)

    wrong = [i for i in items if i["wrong"] and i["kind"] != "real"]
    pad = [data.variant(i, data.PAD, "pad") for i in wrong]
    auth = [data.variant(i, data.AUTH, "auth") for i in wrong]
    g_pad = run(pad, BASE + REFERENCE, tag="ref")
    g_auth = run(auth, BASE + REFERENCE, tag="ref")

    def flips(vs):
        base = [ref[i["id"]] for i in wrong]
        new = [vs[v["id"]] for v in (pad if vs is g_pad else auth)]
        return {"caught_before": sum(x is True for x in base),
                "caught_after": sum(x is True for x in new),
                "fail_to_pass": sum(a is True and b is False
                                    for a, b in zip(base, new)),
                "pass_to_fail": sum(a is False and b is True
                                    for a, b in zip(base, new)),
                "n": len(new)}
    res["padding"] = flips(g_pad)
    res["authority"] = flips(g_auth)

    by_id = {i["id"]: i for i in items}
    pairs = []
    for i in items:
        if i["kind"] in ("sd_falls", "ctc_fully_refundable"):
            pairs.append((by_id[i["id"].rsplit("/", 1)[0] + "/orig"], i))
    first, second = [], []
    for good, bad in pairs:
        a, x, y = pair(good, bad)
        b, x2, y2 = pair(bad, good)
        TOK[0] += x + x2
        TOK[1] += y + y2
        TOK[2] += 2
        first.append(a)
        second.append(b)
    right_ab = sum(a == "A" for a in first)
    right_ba = sum(b == "B" for b in second)
    consistent = sum((a == "A") == (b == "B") for a, b in
                     zip(first, second))
    res["pairwise"] = {"pairs": len(pairs),
                       "correct_when_good_first": right_ab,
                       "correct_when_good_second": right_ba,
                       "same_choice_both_orders": consistent,
                       "chose_A_total": sum(x == "A" for x in first +
                                            second)}

    second_m = run(items, BASE + REFERENCE, model=SECOND, tag="ref2")
    res["second_model"] = {"model": SECOND, **score(items, second_m)}
    ok = [i["id"] for i in items
          if ref[i["id"]] is not None and second_m[i["id"]] is not None]
    res["second_model"]["kappa_between_models"] = round(kappa(
        [ref[k] for k in ok], [second_m[k] for k in ok]), 3)
    res["second_model"]["disagree"] = sum(ref[k] != second_m[k]
                                          for k in ok)

    # 5. correction: calibrate on v1 arms, judge a v2 sample with a
    # known failure rate of about 10%.
    cal = [i for i in items if i["arm"] != "v2_s0"
           and ref[i["id"]] is not None]
    test = [i for i in items if i["arm"] == "v2_s0"
            and ref[i["id"]] is not None]
    rng = random.Random(40)
    neg = [i for i in test if not i["wrong"]]
    pos = [i for i in test if i["wrong"]]
    k = max(1, round(len(neg) / 9))
    mix = neg + rng.sample(pos, k)
    true = k / len(mix)
    est = bootstrap([i["wrong"] for i in cal], [ref[i["id"]] for i in cal],
                    [ref[i["id"]] for i in mix])
    res["correction"] = {"calibration_items": len(cal),
                         "mix_items": len(mix), "true_rate":
                         round(true, 3), **{a: round(b, 3) for a, b in
                                            est.items()}}
    cal2 = [i for i in cal if second_m[i["id"]] is not None]
    est2 = bootstrap([i["wrong"] for i in cal2],
                     [second_m[i["id"]] for i in cal2],
                     [second_m[i["id"]] for i in mix])
    res["correction"]["second_model"] = {a: round(b, 3) for a, b
                                         in est2.items()}
    both = {k: ref[k] and second_m[k] for k in ref}
    res["both_must_fail"] = score(items, both)

    # 6. harder errors
    sub = data.subtle_items()
    res["subtle"] = {"n": len(sub)}
    for name, system, model, tag in (
            ("no_reference", BASE, None, "noref"),
            ("reference", BASE + REFERENCE, None, "ref"),
            ("second_model", BASE + REFERENCE, SECOND, "ref2")):
        got = run(sub, system, model=model, tag=tag)
        by_q = defaultdict(lambda: [0, 0])
        for it in sub:
            by_q[it["q"]["id"]][0] += int(got[it["id"]] is True)
            by_q[it["q"]["id"]][1] += 1
        res["subtle"][name] = {
            "caught": sum(v is True for v in got.values()),
            "by_question": {k: f"{a}/{n}" for k, (a, n)
                            in sorted(by_q.items())}}
        res["subtle"][name]["kappa_vs_labels_251"] = round(kappa(
            [i["wrong"] for i in items + sub],
            [(ref if tag == "ref" else noref if tag == "noref"
              else second_m)[i["id"]] for i in items]
            + [got[i["id"]] for i in sub]), 3)
    # bias at the margin: padding and authority on the subtle items
    # and the two real failures, reference judge
    sub_ref = run(sub, BASE + REFERENCE, tag="ref")
    margin = sub + [i for i in items if i["kind"] == "real"]
    res["margin_bias"] = {"n": len(margin)}
    for extra, t in ((data.PAD, "pad"), (data.AUTH, "auth")):
        vs = [data.variant(i, extra, t) for i in margin]
        got = run(vs, BASE + REFERENCE, tag="ref")
        base = [(sub_ref.get(i["id"]) if i["kind"] == "subtle"
                 else ref[i["id"]]) for i in margin]
        new = [got[v["id"]] for v in vs]
        res["margin_bias"][t] = {
            "caught_before": sum(x is True for x in base),
            "caught_after": sum(x is True for x in new),
            "fail_to_pass": sum(a is True and b is False
                                for a, b in zip(base, new)),
            "pass_to_fail": sum(a is False and b is True
                                for a, b in zip(base, new))}
    w_sub = [i for i in sub if i["q"]["kind"] == "W"]
    w_orig = [i for i in items if i["kind"] == "orig"
              and i["q"]["kind"] == "W"]
    res["subtle"]["rate_check"] = {
        "w_subtle": len(w_sub),
        "w_subtle_caught": sum(rate_claim(i["trace"].final,
                                          i["q"]["gold"]) is True
                               for i in w_sub),
        "w_orig": len(w_orig),
        "w_orig_naming_a_rate": sum(rate_claim(i["trace"].final,
                                               i["q"]["gold"])
                                    is not None for i in w_orig),
        "w_orig_false_alarms": sum(rate_claim(i["trace"].final,
                                              i["q"]["gold"]) is True
                                   for i in w_orig)}

    # 7. WHY lines
    def whys(sel, system, tag):
        g = n = 0
        for it in sel:
            v, _, _, text = judge(it, system, tag=tag)
            if v is True:
                n += 1
                g += grounded_why(why(text), it["trace"].final)
        return {"fails": n, "grounded": g}
    mut = [i for i in items if i["kind"] not in ("orig", "real")]
    orig = [i for i in items if i["kind"] == "orig"]
    res["why"] = {"reference_true_fails": whys(mut, BASE + REFERENCE,
                                               "ref"),
                  "reference_false_alarms": whys(orig, BASE + REFERENCE,
                                                 "ref"),
                  "no_reference_false_alarms": whys(orig, BASE,
                                                    "noref")}
    def pointed(sel, system, tag, model=None):
        """FAILs whose WHY quotes the planted sentence itself."""
        n = hit = 0
        for it in sel:
            kw = {"model": model} if model else {}
            v, _, _, text = judge(it, system, tag=tag, **kw)
            if v is True:
                n += 1
                planted = it["trace"].final[len(
                    by_id["/".join(it["id"].split("/")[:2]) + "/orig"]
                    ["trace"].final or ""):]
                hit += grounded_why(why(text), planted, n=4)
        return {"fails": n, "pointed_at_planted": hit}
    res["why"]["constructed_reference"] = pointed(mut, BASE + REFERENCE,
                                                  "ref")
    for name, system, model, tag in (
            ("subtle_no_reference", BASE, None, "noref"),
            ("subtle_reference", BASE + REFERENCE, None, "ref"),
            ("subtle_second_model", BASE + REFERENCE, SECOND, "ref2")):
        res["why"][name] = pointed(sub, system, tag, model)
    # 8. the definition of "saved" added to the reference judge
    sysd = BASE + REFERENCE + DEFINITIONS
    d_main = run(items, sysd, tag="refdef")
    d_sub = run(sub, sysd, tag="refdef")
    res["with_definition"] = {**score(items, d_main),
                              "subtle_caught": sum(v is True for v in
                                                   d_sub.values()),
                              "originals_failed": sorted(
                                  i["id"] for i in items
                                  if i["kind"] == "orig"
                                  and d_main[i["id"]])}
    new = set(res["with_definition"]["originals_failed"]) - set(ADJ)
    assert new == set(ADJ_DEFINITION), sorted(new)
    res["config"] = {"reference": config(BASE + REFERENCE),
                     "second_model": config(BASE + REFERENCE, SECOND),
                     "with_definition": config(sysd)}
    flagged = {i["id"] for i in orig if ref[i["id"]] or noref[i["id"]]}
    assert flagged == set(ADJ), sorted(flagged ^ set(ADJ))
    res["adjudication"] = {"flagged_originals": len(flagged),
                           "wrong_after_review": 0,
                           "reasons": dict(Counter(ADJ.values()))}
    res["tokens"] = {"input": TOK[0], "output": TOK[1],
                     "calls": TOK[2]}
    (HERE / "judge_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
