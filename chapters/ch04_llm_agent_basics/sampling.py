"""Chapter 4: temperature and sampling on a toy next-token distribution.

The logits are ILLUSTRATIVE, not taken from any model. They stand for a
model that has seen several years' standard deductions and must
continue "The 2025 standard deduction for a single filer is $".
"""
import math
import random

CANDIDATES = {"15,750": 2.0, "15,000": 1.6, "14,600": 1.3,
              "13,850": 0.4, "16,100": 0.2}
# A model whose training data predates the July 2025 act.
STALE = {"15,000": 2.0, "15,750": 1.0, "14,600": 1.3,
         "13,850": 0.4, "16,100": 0.2}


def softmax(logits, temperature=1.0):
    if temperature <= 0:
        best = max(logits, key=logits.get)
        return {k: 1.0 if k == best else 0.0 for k in logits}
    m = max(logits.values())
    ex = {k: math.exp((v - m) / temperature) for k, v in logits.items()}
    z = sum(ex.values())
    return {k: e / z for k, e in ex.items()}


def sample(probs, rng):
    r, acc = rng.random(), 0.0
    for k, p in probs.items():
        acc += p
        if r <= acc:
            return k
    return k


def main():
    for name, logits in (("current", CANDIDATES), ("stale", STALE)):
        print(f"-- {name} model")
        table(logits)


def table(logits):
    for t in (0, 0.5, 1.0, 1.5):
        p = softmax(logits, t)
        rng = random.Random(7)
        draws = [sample(p, rng) for _ in range(1000)]
        right = draws.count("15,750") / 10
        print(f"T={t:<4} P(15,750)={p['15,750']:.2f}  "
              f"right in 1000 draws: {right:.1f}%")


if __name__ == "__main__":
    main()
