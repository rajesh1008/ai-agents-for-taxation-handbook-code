"""Chapter 15 experiment: read eight synthetic W-2s five ways.

Conditions: born-digital text layer (rules, no model); a clean page
image (110 dpi), an office scan, a phone-like photo, and the same photo
after preprocessing, each read by open-source OCR (RapidOCR) plus layout
anchoring. The vision-model reader (extract.read_image) plugs into the
same harness with --vlm when an API key is configured. For
every field we record correct / wrong / null, the model's own confidence,
whether a check implicated the field, and where the router sent it. The
number that matters is the last column: wrong values the router would
have auto-accepted.

Run from code/:  python -m chapters.ch15_documents.run_experiment [--backend replay]
"""
import argparse
import json
from pathlib import Path

from levy.documents import synth
from levy.documents.checks import w2_internal, w2_vs_paystub, corroborated
from levy.documents.extract import (from_text_layer, read_image, score,
                                    from_ocr, ocr_tokens, preprocess)
from levy.documents.routing import Router, State
from levy.documents.schema import schema
from levy.llm.client import LLM
from chapters.ch15_documents.fixtures import all_w2s, all_stubs

MONEY = ["wages", "fed_withholding", "ss_wages", "ss_tax", "medicare_wages",
         "medicare_tax", "state_wages", "state_withholding", "local_wages",
         "local_withholding"]
TEXT = ["employer_ein", "employer_name", "employee_ssn_last4", "employee_name"]
OUT = Path(__file__).with_name("experiment_results.json")


CONDS = ["text layer", "clean image", "office scan", "phone photo",
         "poor photo", "poor + preprocess"]


def images(pdf, seed):
    clean = synth.render_png(pdf, 110)
    scan = synth.degrade(synth.render_png(pdf, 150), seed=seed, angle=1.5,
                         blur=0.6, quality=60, scale=1.0, glare=False)
    photo = synth.degrade(synth.render_png(pdf, 200), seed=seed, angle=3,
                          blur=1.0, quality=45, scale=0.75)
    poor = synth.degrade(clean, seed=seed)
    return {"clean image": (clean, "image/png"),
            "office scan": (scan, "image/jpeg"),
            "phone photo": (photo, "image/jpeg"),
            "poor photo": (poor, "image/jpeg"),
            "poor + preprocess": (preprocess(poor), "image/png")}


def run(backend="xai", verbose=True, vlm=False, threshold=0.70):
    s = schema("W-2", 2025)
    llm = LLM(backend, max_tokens=1500) if vlm else None
    engine = None
    if not vlm:
        from rapidocr_onnxruntime import RapidOCR
        engine = RapidOCR()
    router = Router(threshold=threshold)     # 0.70: calibrated by sweep()
    rows, tokens = [], [0, 0]
    stubs = all_stubs()
    for seed, (key, w) in enumerate(all_w2s().items()):
        pdf = synth.w2_pdf(w)
        truth = w.truth()
        readers = {"text layer": lambda: from_text_layer(key, synth.text_layer(pdf), s)}
        for cond, (img, mt) in images(pdf, seed + 3).items():
            if vlm:
                readers[cond] = (lambda img=img, mt=mt:
                                 read_image(llm, key, img, s, mt))
            else:
                readers[cond] = (lambda img=img:
                                 from_ocr(key, ocr_tokens(img, engine), s))
        for cond, fn in readers.items():
            ex = fn()
            tokens[0] += ex.tokens[0]
            tokens[1] += ex.tokens[1]
            sc = score(ex, truth, MONEY + TEXT)
            internal = w2_internal(ex)
            findings = internal + w2_vs_paystub(ex, stubs[key])
            dec = router.route(ex, s, findings)
            dec_internal = Router(threshold=threshold).route(ex, s, internal)
            corr_i, corr_all = corroborated(internal), corroborated(findings)
            for n in MONEY + TEXT:
                fv = ex.fields.get(n)
                v = None if fv is None else fv.value
                d = dec.get(n)
                rows.append({
                    "doc": key, "cond": cond, "field": n,
                    "kind": "money" if n in MONEY else "text",
                    "truth": str(truth[n]), "read": None if v is None else str(v),
                    "raw": None if fv is None else fv.raw,
                    "correct": bool(sc[n]), "null": v is None,
                    "conf": None if fv is None else fv.confidence,
                    "state": None if d is None else d.state.value,
                    "state_internal_only": (None if n not in dec_internal
                                            else dec_internal[n].state.value),
                    "corr_internal": n in corr_i, "corr_all": n in corr_all,
                    "flagged": [f.check for f in findings
                                if not f.ok and n in f.fields],
                })
    # experiment_results.json is the run the book reports; other backends
    # write beside it instead of over it.
    out = OUT if backend in ("anthropic", "replay") else \
        OUT.with_name(f"experiment_results_{backend}.json")
    out.write_text(json.dumps({"rows": rows, "tokens": tokens}, indent=1))
    if verbose:
        report(rows, tokens)
    return rows, tokens


def report(rows, tokens):
    conds = CONDS
    print(f"{'condition':<18} {'fields':>6} {'right':>6} {'wrong':>6} "
          f"{'null':>5} {'review':>6} {'silent':>6}")
    for c in conds:
        r = [x for x in rows if x["cond"] == c]
        wrong = [x for x in r if not x["correct"] and not x["null"]]
        silent = [x for x in wrong if x["state"] == State.AUTO_ACCEPTED.value]
        review = [x for x in r if x["state"] in (State.NEEDS_REVIEW.value,
                                                 State.ASK_CLIENT.value)]
        print(f"{c:<18} {len(r):>6} {sum(x['correct'] for x in r):>6} "
              f"{len(wrong):>6} {sum(x['null'] for x in r):>5} "
              f"{len(review):>6} {len(silent):>6}")
    print("tokens in/out", tokens)
    print("threshold sweep over clean, scan and phone (non-null fields):")
    for t, rule, auto, bad, rev in sweep(rows):
        print(f"  {t:.2f} {rule:<20} auto {auto:>4} wrong-auto {bad:>3} review {rev:>4}")
    for x in rows:
        if not x["correct"]:
            print("  ", x["cond"], x["doc"], x["field"], "truth", x["truth"],
                  "read", x["read"], "conf", x["conf"], x["state"], x["flagged"])


def sweep(rows, conds=("clean image", "office scan", "phone photo"),
          thresholds=(0.70, 0.75, 0.80, 0.85, 0.90)):
    """Auto-accept rule at each threshold, with and without the
    corroboration requirement. Returns rows of (threshold, rule, auto,
    wrong_auto, review)."""
    r = [x for x in rows if x["cond"] in conds and not x["null"]]
    out = []
    for t in thresholds:
        for rule in ("confidence only", "confidence + check"):
            if rule == "confidence only":
                auto = [x for x in r if x["conf"] >= t]
            else:
                auto = [x for x in r if x["conf"] >= t and x["corr_all"]
                        and not x["flagged"]]
            out.append((t, rule, len(auto), sum(not x["correct"] for x in auto),
                        len(r) - len(auto)))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    ap.add_argument("--vlm", action="store_true")
    a = ap.parse_args()
    run(a.backend, vlm=a.vlm)
