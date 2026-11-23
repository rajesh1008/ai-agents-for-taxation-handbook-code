"""Experiment 1 (Chapter 55): letters and consents for 4,950 clients.

Counts the letter variants, the optional clauses, and the separate
7216 consent documents (one per signer) the rules produce, against the
2027 practice of one letter for everyone with a general AI paragraph
and two consents per client regardless of signer or disclosure.
Run: python3 -m chapters.ch55_trust_pack.letter_exp
"""
import json
from collections import Counter
from pathlib import Path

from chapters.ch55_trust_pack.clients import clients
from levy.trust.letter import clauses, consents, is_1040, variant

HERE = Path(__file__).parent


def main():
    cs = clients()
    var = Counter(variant(c) or "(base)" for c in cs)
    opt = Counter(k.key for c in cs for k in clauses(c))
    docs = [consents(c) for c in cs]
    n_docs = sum(len(d) for d in docs)
    old_docs = 2 * len(cs)
    # 2027 letter: one variant, two consents per client, one signer;
    # the second spouse never signed, and non-1040 clients signed a
    # separate form they didn't need
    second = sum(1 for c in cs if is_1040(c) and c.joint and
                 (c.pune or c.model_provider))
    unneeded = sum(2 for c in cs if not is_1040(c))
    out = {"clients": len(cs), "variants": len(var),
           "top_variants": var.most_common(8),
           "clause_counts": dict(opt),
           "consent_docs": n_docs, "consent_docs_2027": old_docs,
           "joint_second_signer_missing_2027": second,
           "non1040_separate_forms_2027": unneeded,
           "clients_no_separate_consent": sum(1 for d in docs if not d),
           "co_notice": opt.get("co_admt", 0),
           "ai_use_texts": len({k.text for c in cs for k in clauses(c)
                                if k.key == "ai_use"}),
           "ai_use_top": Counter(k.text for c in cs for k in clauses(c)
                                 if k.key == "ai_use").most_common(3)}
    (HERE / "letter_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
