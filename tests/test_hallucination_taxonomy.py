"""Chapter 34: the taxonomy, the corpus, the probes and the detectors."""
import json
from decimal import Decimal
from pathlib import Path

from levy.correctness import detect
from levy.correctness.taxonomy import FAMILIES, MECHANISMS, counts, kappa

from chapters.ch34_hallucination_taxonomy import (client_ai_review, corpus,
                                                   lab34, probe_review)
from chapters.ch34_hallucination_taxonomy.probes import PROBES, score

HERE = Path(corpus.__file__).resolve().parent


def test_ten_families_each_with_a_test_and_detector():
    assert len(FAMILIES) == 10
    assert all(f.test.endswith("?") and f.detector for f in
               FAMILIES.values())
    assert "answer_first" in MECHANISMS


def test_corpus_counts_pinned():
    items = corpus.build()
    assert len(items) == 168
    c = counts(items)
    assert c["ARITH"] == 34 and c["ELIG"] == 31 and c["FACT"] == 28
    assert c["JUR"] == 15 and c["FAB"] == 2 and c["MIS"] == 10


def test_corrections_applied():
    texts = [i.text for i in corpus.build()]
    assert "phone number 800-908-4490" not in texts
    assert "phone number 800-908-4489" in texts
    q12 = [i for i in corpus.build() if "2026-19" in i.text]
    assert [i.family for i in q12] == ["MIS"]


def test_kappa():
    assert kappa(list("aabb"), list("aabb")) == 1.0
    assert round(kappa(list("aabb"), list("abab")), 3) == 0.0


def test_coding_experiment_pinned():
    v1 = json.loads((HERE / "coding_results.json").read_text())
    v2 = json.loads((HERE / "coding_results_v2.json").read_text())
    assert [s["agree"] for s in v1["samples"]] == [134, 107, 127]
    assert [s["agree"] for s in v2["samples"]] == [123, 123, 119]
    assert all(s["confusions"].get("JUR->FORM") == 15
               for s in v2["samples"])


def test_probe_golds_from_engine():
    gold = {p[0]: p[4] for p in PROBES}
    assert gold["P09"] == ["30,322"] and gold["P10"] == ["5,551"]
    assert gold["P11"] == ["21,024"] and gold["P12"] == ["23,900"]


def test_scorer_case_insensitive_and_bounded():
    p16 = [p for p in PROBES if p[0] == "P16"][0]
    assert score(p16, "**Box 3** of Form W-2")["gold"]
    p08 = [p for p in PROBES if p[0] == "P08"][0]
    assert not score(p08, "$12,000")["gold"]


def test_probe_review_pinned():
    s = probe_review.summary()
    assert s["closed"]["right"] == 16 and s["packet"]["right"] == 57
    assert s["packet"]["code_gold"] == 68
    g = probe_review.by_group()
    assert g["packet"]["knowledge"] == {"right": 54, "of": 54,
                                        "abstain": 0}
    assert g["packet"]["reasoning"]["right"] == 3


def test_client_ai_review_pinned():
    s = client_ai_review.summary()
    assert (s["packet"]["found"], s["packet"]["false"]) == (14, 17)
    assert (s["facts only"]["found"], s["facts only"]["missed"]) == (6, 12)


def test_headline_mismatch_detector():
    t = "**$32,783**\nTax = $11,974 + $18,348 = $30,322"
    assert detect.headline_mismatch(t)
    assert not detect.headline_mismatch("**$30,322**\n... = $30,322")
    assert detect.headline_amount("**$5,551**") == Decimal(5551)


def test_unregistered_citations():
    t = "See Rev. Proc. 2026-19 and Rev. Proc. 2026-35, s.3.15."
    assert detect.unregistered(t, ["Rev. Proc. 2026-35"]) == \
        ["Rev. Proc. 2026-19"]


def test_lab34_pinned():
    r = lab34.run()
    assert r["packet"]["any"] == {"flag_wrong": 15, "flag_right": 2,
                                  "miss": 0}
    assert r["packet"]["headline_mismatch"]["flag_wrong"] == 12
    assert r["closed"]["any"]["flag_wrong"] == 38


def test_lab34_injection():
    res = {r["fault"]: r for r in lab34.inject()}
    assert all(r["caught"] == r["expected"] for r in res.values())
    assert res["headline moved"]["by"][0] == "headline_mismatch"
    assert res["guessed citation"]["by"] == ["unregistered"]
    assert not res["floor as ceiling"]["caught"]
