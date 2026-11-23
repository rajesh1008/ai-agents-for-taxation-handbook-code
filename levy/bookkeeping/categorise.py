"""Transaction categorisation as a cascade: rules, then similarity, then a model,
then a person. Each stage may abstain, and abstaining is a good outcome.

  1. Payee rules learned from history: a normalised payee that was coded to one
     account at least `min_count` times and `min_share` of the time.
  2. Nearest neighbours by character n-gram similarity (TF-IDF): label only when
     the neighbours agree and are close.
  3. A model with the chart of accounts, allowed to answer ASK.
  4. Everything else is a question for the client.

Nothing here posts. Every label is a proposal with its stage and reason.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

ASK = "ASK"


def payee_key(text: str) -> str:
    """Normalise a bank descriptor to a payee key: drop reference numbers,
    store numbers, dates and punctuation; keep the first three words."""
    t = text.upper()
    t = re.sub(r"[#*]", " ", t)
    t = re.sub(r"\b(?:ST-|T-|REF|INV|PO)\s*\S*", " ", t)
    t = re.sub(r"\b\S*\d\S*\b", " ", t)
    t = re.sub(r"[^A-Z& ]", " ", t)
    words = [w for w in t.split() if w not in {"ACH", "DEBIT", "CREDIT", "ONLINE", "IN", "CARMEL", "INC", "CO"}]
    return " ".join(words[:3])


@dataclass(frozen=True)
class Label:
    txn_id: str
    account: str              # an account code, a split template, or ASK
    stage: str                # rules | similar | model | person
    reason: str


@dataclass
class PayeeRules:
    rules: Dict[str, str]
    inconsistent: Dict[str, Counter]
    max_amount: Dict[str, float] = None
    amount_guard: float = 0.0          # e.g. 2.0: ask when |amount| > 2x the payee's largest in history

    @classmethod
    def learn(cls, history: Sequence[dict], min_count: int = 3, min_share: float = 0.95,
              amount_guard: float = 0.0) -> "PayeeRules":
        by = defaultdict(Counter)
        mx = defaultdict(float)
        for r in history:
            k = payee_key(r["text"])
            by[k][r["gold"]] += 1
            mx[k] = max(mx[k], abs(float(r["amount"])))
        rules, bad = {}, {}
        for k, c in by.items():
            acct, n = c.most_common(1)[0]
            total = sum(c.values())
            if total >= min_count and n / total >= min_share:
                rules[k] = acct
            elif total >= min_count:
                bad[k] = c
        return cls(rules, bad, dict(mx), amount_guard)

    def label(self, txn: dict) -> Optional[Label]:
        k = payee_key(txn["text"])
        if k in self.rules and self.amount_guard and \
                abs(float(txn["amount"])) > self.amount_guard * self.max_amount.get(k, 0.0):
            return Label(txn["id"], ASK, "rules",
                         f"payee '{k}' known, but {abs(float(txn['amount'])):,.2f} is more than "
                         f"{self.amount_guard:g}x its largest in history ({self.max_amount[k]:,.2f})")
        if k in self.rules:
            return Label(txn["id"], self.rules[k], "rules", f"payee '{k}' always {self.rules[k]} in history")
        if k in self.inconsistent:
            c = self.inconsistent[k]
            return Label(txn["id"], ASK, "rules", f"payee '{k}' coded {len(c)} ways in history: {dict(c)}")
        return None


class Similar:
    """k nearest neighbours over character n-grams of the descriptor."""

    def __init__(self, history: Sequence[dict], k: int = 5, min_sim: float = 0.6):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.k, self.min_sim = k, min_sim
        self.texts = [payee_key(r["text"]) for r in history]
        self.labels = [r["gold"] for r in history]
        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
        self.X = self.vec.fit_transform(self.texts)

    def label(self, txn: dict) -> Optional[Label]:
        import numpy as np
        q = self.vec.transform([payee_key(txn["text"])])
        sims = (self.X @ q.T).toarray().ravel()
        top = np.argsort(-sims)[: self.k]
        if sims[top[0]] < self.min_sim:
            return None
        votes = Counter(self.labels[i] for i in top if sims[i] >= self.min_sim)
        acct, n = votes.most_common(1)[0]
        if n < len([i for i in top if sims[i] >= self.min_sim]):
            return Label(txn["id"], ASK, "similar", f"neighbours disagree: {dict(votes)}")
        return Label(txn["id"], acct, "similar", f"{n} neighbours agree, best similarity {sims[top[0]]:.2f}")


def cascade(txns: Sequence[dict], rules: PayeeRules, similar: Optional[Similar],
            model_labels: Dict[str, Label]) -> List[Label]:
    out = []
    for t in txns:
        lab = rules.label(t)
        if lab is None and similar is not None:
            lab = similar.label(t)
        if lab is None:
            lab = model_labels.get(t["id"])
        if lab is None:
            lab = Label(t["id"], ASK, "person", "no stage could label it")
        out.append(lab)
    return out


def score(labels: Sequence[Label], gold: Dict[str, str]) -> Dict[str, object]:
    auto = [l for l in labels if l.account != ASK]
    correct = [l for l in auto if l.account == gold[l.txn_id]]
    ask_gold = [i for i, g in gold.items() if g == ASK]
    by_id = {l.txn_id: l for l in labels}
    return dict(n=len(labels), auto=len(auto), correct=len(correct), wrong=len(auto) - len(correct),
                asked=len(labels) - len(auto),
                ambiguous_auto_labelled=sum(1 for i in ask_gold if i in by_id and by_id[i].account != ASK),
                accuracy_auto=round(len(correct) / len(auto), 3) if auto else None,
                by_stage=dict(Counter(l.stage for l in labels)))


def export_bank_rules(rules: PayeeRules, coa: Dict[str, str], guard: float = 2.0) -> List[dict]:
    """Learned payee rules as rows a person can type or import into the
    accounting package's own bank rules: contains-text, account, and an
    amount ceiling at `guard` times the payee's largest amount in history."""
    rows = []
    for k, acct in sorted(rules.rules.items()):
        if acct.startswith("SPLIT"):
            continue                          # splits stay with the agent and a person
        rows.append(dict(description_contains=k, account=acct, account_name=coa.get(acct, ""),
                         amount_at_most=f"{rules.max_amount.get(k, 0.0) * guard:.2f}"))
    return rows
