"""Ten families of tax hallucination (Chapter 34).

A family says what is wrong with a statement, judged against the
evidence a reviewer would use. It says nothing about why the model
wrote it; mechanisms are recorded separately, because one family can
have several causes and one cause can produce several families.
"""
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class Family:
    code: str
    name: str
    test: str            # the question a reviewer asks
    evidence: str        # what settles it
    detector: str        # the Levy check that targets it


FAMILIES: Dict[str, Family] = {f.code: f for f in [
    Family("FAB", "Fabricated authority",
           "Does the cited provision, ruling, case or revision exist?",
           "the official source, opened", "citation resolver (Ch36)"),
    Family("MIS", "Misattributed authority",
           "Does the cited source, at that pinpoint, say this?",
           "the cited text", "entailment check (Ch36)"),
    Family("STALE", "Stale rule or amount",
           "Was this right once and superseded before the year asked?",
           "the dated rule pack", "rule-pack values in the packet (Ch18)"),
    Family("YEAR", "Wrong tax year",
           "Is a fact or rule from one year presented as another's?",
           "the year on the request and on the source", "year guard in "
           "tool schemas (Ch22)"),
    Family("ELIG", "Misapplied rule or eligibility",
           "Is a real rule applied where its conditions fail, or with "
           "the wrong logic?", "the rule's conditions and the facts",
           "rules engine (Ch18) and decision router (Ch32, Ch33)"),
    Family("FORM", "Form, line, code or table misuse",
           "Is the right number on the wrong line, box, row or form, or "
           "a code read wrongly?", "the form, its instructions, the "
           "code table", "schema gate (Ch37)"),
    Family("JUR", "Jurisdiction or source confusion",
           "Does this belong to another jurisdiction, regime or "
           "product?", "the scope of the request", "foreign-content "
           "check (Ch33)"),
    Family("FACT", "Invented fact",
           "Is a fact about the taxpayer, the case, the history or the "
           "process stated without evidence or against it?",
           "the file and the packet", "packet-number check (Ch32)"),
    Family("ARITH", "Arithmetic or aggregation slip",
           "Does the number recompute from its inputs?",
           "recomputation", "arithmetic verifier (Ch35)"),
    Family("OMIT", "Material omission",
           "Is something missing that changes the result or the "
           "action?", "the complete answer", "coverage checks against "
           "the engine's list (Ch23, Ch32)"),
]}

MECHANISMS = {
    "prior": "the most frequent value or pattern in training text wins",
    "cutoff": "the rule changed after the model's training data",
    "copy": "text in the context window was copied without checking "
            "its scope or date",
    "guess": "a gap was filled with a plausible guess instead of a "
             "question",
    "no_compute": "the model did arithmetic in text",
    "rule_shape": "a rule's surface pattern was matched without its "
                  "conditions",
    "retrieval": "the right source was not retrieved",
    "salience": "a required item was not prominent in the input",
    # added 14 September 2027 from Experiment 3 (Chapter 34)
    "answer_first": "the headline answer is written before the "
                    "working, and the working does not revise it",
}


@dataclass
class Item:
    id: str
    chapter: int
    experiment: str
    surface: str          # client draft, work product, review, memo, tool
    text: str
    family: str
    mechanism: str
    note: str = ""

    def __post_init__(self):
        assert self.family in FAMILIES, self.family
        assert self.mechanism in MECHANISMS, self.mechanism


def counts(items: List[Item], key="family") -> Counter:
    return Counter(getattr(i, key) for i in items)


def spread(items: List[Item]) -> Dict[str, int]:
    """Distinct experiments in which each family appears."""
    seen: Dict[str, set] = {}
    for i in items:
        seen.setdefault(i.family, set()).add((i.chapter, i.experiment))
    return {k: len(v) for k, v in seen.items()}


def kappa(a: List[str], b: List[str]) -> float:
    """Cohen's kappa for two codings of the same items."""
    assert len(a) == len(b) and a
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb.get(k, 0) for k in ca) / (n * n)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)
