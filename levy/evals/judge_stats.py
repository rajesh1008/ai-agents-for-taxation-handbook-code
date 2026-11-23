"""Statistics for model judges (Chapter 40).

A judge with known sensitivity (it calls a real failure a failure)
and specificity (it calls a real pass a pass) reports a failure rate
that is biased whenever either is below 1. Rogan and Gladen (1978)
give the correction used in epidemiology for imperfect tests:

    true rate = (observed rate + specificity - 1)
                / (sensitivity + specificity - 1)

The correction is only as good as the sensitivity and specificity,
which are themselves estimates from a labelled sample, so the interval
comes from a bootstrap that resamples the labelled sample as well as
the judged one.
"""
import random
from typing import Dict, List, Sequence, Tuple


def sens_spec(gold: Sequence[bool], pred: Sequence[bool]
              ) -> Tuple[float, float]:
    pos = [p for g, p in zip(gold, pred) if g]
    neg = [p for g, p in zip(gold, pred) if not g]
    if not pos or not neg:
        raise ValueError("need labelled failures and passes")
    return sum(pos) / len(pos), sum(not p for p in neg) / len(neg)


def rogan_gladen(observed: float, sens: float, spec: float) -> float:
    j = sens + spec - 1
    if j <= 0:
        raise ValueError("judge no better than chance")
    return min(1.0, max(0.0, (observed + spec - 1) / j))


def bootstrap(cal_gold: List[bool], cal_pred: List[bool],
              judged: List[bool], n: int = 2000, seed: int = 7
              ) -> Dict[str, float]:
    """Point estimate and 95% interval for the corrected rate."""
    rng = random.Random(seed)
    s, p = sens_spec(cal_gold, cal_pred)
    point = rogan_gladen(sum(judged) / len(judged), s, p)
    est = []
    cal = list(zip(cal_gold, cal_pred))
    for _ in range(n):
        c = [rng.choice(cal) for _ in cal]
        j = [rng.choice(judged) for _ in judged]
        try:
            s_, p_ = sens_spec([g for g, _ in c], [q for _, q in c])
            est.append(rogan_gladen(sum(j) / len(j), s_, p_))
        except ValueError:
            continue
    est.sort()
    return {"observed": sum(judged) / len(judged), "corrected": point,
            "lo": est[int(0.025 * len(est))],
            "hi": est[int(0.975 * len(est)) - 1],
            "sens": s, "spec": p}
