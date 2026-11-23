"""Experiment 3: a tamper-evident ledger for a season (Chapter 60).

A season's ledger for Ashgrove: 4,300 returns at the peak day's
measured mix of model calls (1,801 calls for 330 returns) plus four
review events per return (assign, review, approve, sign; Chapter 58),
written as 72 days of entries. Entries are canonical JSON ledger rows
(hashes and tags only, no text). Two structures over the same rows:
  chain   Chapter 50's hash chain (levy/incident/evidence.py style)
  merkle  RFC 9162 tree (levy/obs/merkle.py), root anchored each day
Measured: time to build, proof size and time for one entry, and what
each detects among five tampering cases, including an insider who
rewrites the whole log after the fact.
No model calls. Writes merkle_results.json.
Run: python3 -m chapters.ch60_observability.merkle_exp
"""
import hashlib
import json
import random
import time
from pathlib import Path

from levy.obs import merkle as M

HERE = Path(__file__).parent
RETURNS, DAYS = 4300, 72
CALLS_PER_RETURN = 1801 / 330
REVIEW_EVENTS = 4


def rows(seed=60):
    rng = random.Random(seed)
    out = []
    n_calls = round(RETURNS * CALLS_PER_RETURN)
    stages = ["extract"] * 811 + ["note", "review", "letter"] * 330
    for i in range(n_calls):
        st = rng.choice(stages)
        out.append({"i": i, "kind": "model", "stage": st,
                    "return": f"R{rng.randrange(RETURNS):04d}",
                    "model": "grok-4.20-0309-non-reasoning",
                    "prompt_sha": hashlib.sha256(
                        f"p{i}".encode()).hexdigest(),
                    "reply_sha": hashlib.sha256(
                        f"r{i}".encode()).hexdigest()})
    for r in range(RETURNS):
        for ev in ("assign", "review", "approve", "sign"):
            out.append({"i": len(out), "kind": "person", "event": ev,
                        "return": f"R{r:04d}"})
    rng.shuffle(out)
    for k, row in enumerate(out):
        row["i"] = k
        row["day"] = k * DAYS // len(out)
    return out


def enc(row):
    return json.dumps(row, sort_keys=True, separators=(",", ":")).encode()


def chain(entries):
    prev, hs = "0" * 64, []
    for e in entries:
        prev = hashlib.sha256(prev.encode() + e).hexdigest()
        hs.append(prev)
    return hs


def main():
    R = rows()
    E = [enc(r) for r in R]
    n = len(E)
    out = {"entries": n, "bytes": sum(len(e) for e in E)}
    t = time.perf_counter()
    ch = chain(E)
    out["chain_build_s"] = round(time.perf_counter() - t, 3)
    t = time.perf_counter()
    L = [M.leaf(e) for e in E]
    root = M.mth(L)
    out["merkle_build_s"] = round(time.perf_counter() - t, 3)
    # daily anchors: tree size at the end of each day
    ends = [max(i for i, r in enumerate(R) if r["day"] == d) + 1
            for d in range(DAYS)]
    anchors = {}
    t = time.perf_counter()
    for m in ends:
        anchors[m] = M.mth(L[:m])
    out["anchor_compute_s"] = round(time.perf_counter() - t, 2)
    # one entry's proof
    m = n // 3
    t = time.perf_counter()
    proof = M.inclusion_proof(m, L)
    out["inclusion_proof_hashes"] = len(proof)
    out["inclusion_proof_bytes"] = 32 * len(proof)
    ok = M.verify_inclusion(m, n, L[m], proof, root)
    out["inclusion_verify_ok"] = ok
    out["inclusion_s"] = round(time.perf_counter() - t, 4)
    out["chain_entries_to_replay_for_one_entry"] = n - m
    first = ends[0]
    cp = M.consistency_proof(first, L)
    out["consistency_proof_hashes_day1_to_end"] = len(cp)
    out["consistency_ok"] = M.verify_consistency(first, n, anchors[first],
                                                 root, cp)
    # tampering cases on a copy
    cases = {}

    def check(E2, label):
        L2 = [M.leaf(e) for e in E2]
        res = {}
        # chain: recompute and compare with the stored head
        res["chain_detects"] = chain(E2)[-1] != ch[-1] if E2 else True
        # merkle: anchored roots from earlier days must be consistent
        bad_days = 0
        for d_end in ends[:-1]:
            if d_end > len(L2):
                bad_days += 1
                continue
            if M.mth(L2[:d_end]) != anchors[d_end]:
                bad_days += 1
        res["merkle_anchor_mismatches"] = bad_days
        res["merkle_detects"] = bad_days > 0 or M.mth(L2) != root
        cases[label] = res

    k = ends[10] - 5          # an entry from day 11
    E2 = list(E)
    E2[k] = E2[k].replace(b'"sign"', b'"approve"') if b'"sign"' in \
        E2[k] else E2[k] + b" "
    check(E2, "edit one entry")
    E2 = E[:k] + E[k + 1:]
    check(E2, "delete one entry")
    E2 = list(E)
    E2[k], E2[k + 1] = E2[k + 1], E2[k]
    check(E2, "swap two entries")
    E2 = E[:ends[60]]
    check(E2, "truncate the last 11 days")
    # insider rewrites everything and recomputes chain and tree, but
    # can't change roots already published outside the firm
    E2 = list(E)
    E2[k] = E2[k] + b" "
    L2 = [M.leaf(e) for e in E2]
    res = {"chain_detects_without_anchor": False,
           "merkle_detects_without_anchor": False,
           "chain_detects_with_anchored_head":
               chain(E2)[ends[10] - 1] != ch[ends[10] - 1],
           "merkle_detects_with_anchors":
               any(M.mth(L2[:d]) != anchors[d] for d in ends[10:])}
    cases["insider rewrites the whole log"] = res
    out["tamper"] = cases
    out["anchors_per_season"] = len(ends)
    out["anchor_bytes_per_season"] = 32 * len(ends)
    (HERE / "merkle_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
