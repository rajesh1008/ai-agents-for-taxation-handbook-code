"""Experiment 3: capacity for agents on the peak day (Chapter 59).

Chapter 56's simulated peak day (330 returns, measured calls and token
sizes, no faulty release) against the provider's published limits for
grok-4.20 on us-east-1 as read on 22 November 2026: 1,800 requests and
10,000,000 tokens a minute. Reports the busiest minute's requests and
tokens, the headroom multiple on each, and the volume multiple at which
the busiest minute would first hit a limit. Then the box: how many
documents an hour the local 7B model can read on the CPU (Chapter 57)
against the documents an hour that need a model on the peak day.
No model calls. Writes capacity_results.json.
Run: python3 -m chapters.ch59_seasonality.capacity_exp
"""
import json
from collections import Counter
from pathlib import Path

from chapters.ch59_seasonality.lab59 import LOCAL_S, day

HERE = Path(__file__).parent
RPM, TPM = 1800, 10_000_000


def main():
    ev = day()
    req, tok = Counter(), Counter()
    hour_docs = Counter()
    for t, u, st, p, o in ev:
        m = int(t // 60)
        req[m] += 1
        tok[m] += p + o
        if st == "extract":
            hour_docs[int(t // 3600)] += 1
    peak_r, peak_t = max(req.values()), max(tok.values())
    out = {"calls": len(ev), "tokens": sum(tok.values()),
           "busiest_minute_requests": peak_r,
           "busiest_minute_tokens": peak_t,
           "rpm_headroom": round(RPM / peak_r, 1),
           "tpm_headroom": round(TPM / peak_t, 1),
           "volume_multiple_to_limit": round(min(RPM / peak_r,
                                                 TPM / peak_t), 1),
           "local_docs_per_hour": round(3600 / LOCAL_S),
           "peak_hour_model_docs": max(hour_docs.values())}
    (HERE / "capacity_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
