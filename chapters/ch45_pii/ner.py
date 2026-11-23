"""A trained named-entity recogniser as a local names layer (Ch. 45).

dslim/bert-base-NER is BERT-base fine-tuned on CoNLL-2003 English
(PER, ORG, LOC, MISC), MIT licence, about 110 million parameters. It
runs on the box's CPU through Hugging Face transformers. Only PER
spans are used: they find people the client record doesn't know.
"""
from functools import lru_cache
from typing import List

from levy.security.pii import Span

MODEL = "dslim/bert-base-NER"


@lru_cache(maxsize=1)
def _pipe():
    from transformers import pipeline
    return pipeline("token-classification", model=MODEL,
                    aggregation_strategy="simple", device="cpu",
                    model_kwargs={"use_safetensors": True})  # Ch48


def people(text: str, min_score: float = 0.80) -> List[Span]:
    out = []
    for e in _pipe()(text):
        if e["entity_group"] == "PER" and e["score"] >= min_score and \
                len(e["word"]) > 1 and not e["word"].startswith("#"):
            out.append(Span("NAME", e["start"], e["end"],
                            text[e["start"]:e["end"]], "ner", None))
    return out
