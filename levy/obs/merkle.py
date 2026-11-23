"""A Merkle-tree audit log in the style of RFC 9162 (Chapter 60).

Leaf hash  = SHA-256(0x00 || entry)
Node hash  = SHA-256(0x01 || left || right)
The tree over n entries splits at k, the largest power of two smaller
than n (RFC 9162 section 2.1.1). An inclusion proof shows one entry is
in a tree with a given root using about log2(n) hashes; a consistency
proof shows a later tree contains an earlier one unchanged, so a root
published (anchored) yesterday binds every entry made before it.
"""
from __future__ import annotations

import hashlib
from typing import List


def _h(b: bytes) -> bytes:
    return hashlib.sha256(b).digest()


def leaf(entry: bytes) -> bytes:
    return _h(b"\x00" + entry)


def node(a: bytes, b: bytes) -> bytes:
    return _h(b"\x01" + a + b)


def _k(n: int) -> int:
    k = 1
    while k << 1 < n:
        k <<= 1
    return k


def mth(leaves: List[bytes]) -> bytes:
    n = len(leaves)
    if n == 0:
        return _h(b"")
    if n == 1:
        return leaves[0]
    k = _k(n)
    return node(mth(leaves[:k]), mth(leaves[k:]))


def inclusion_proof(m: int, leaves: List[bytes]) -> List[bytes]:
    n = len(leaves)
    if n <= 1:
        return []
    k = _k(n)
    if m < k:
        return inclusion_proof(m, leaves[:k]) + [mth(leaves[k:])]
    return inclusion_proof(m - k, leaves[k:]) + [mth(leaves[:k])]


def verify_inclusion(m: int, n: int, leaf_hash: bytes,
                     proof: List[bytes], root: bytes) -> bool:
    """RFC 9162 section 2.1.3.2."""
    if m >= n:
        return False
    fn, sn, r = m, n - 1, leaf_hash
    for p in proof:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            r = node(p, r)
            if not fn & 1:
                while fn and not fn & 1:
                    fn >>= 1
                    sn >>= 1
        else:
            r = node(r, p)
        fn >>= 1
        sn >>= 1
    return sn == 0 and r == root


def consistency_proof(m: int, leaves: List[bytes]) -> List[bytes]:
    """Proof that the first m leaves are a prefix of all len(leaves)."""
    return _subproof(m, leaves, True)


def _subproof(m, leaves, b):
    n = len(leaves)
    if m == n:
        return [] if b else [mth(leaves)]
    k = _k(n)
    if m <= k:
        return _subproof(m, leaves[:k], b) + [mth(leaves[k:])]
    return _subproof(m - k, leaves[k:], False) + [mth(leaves[:k])]


def verify_consistency(m: int, n: int, old: bytes, new: bytes,
                       proof: List[bytes]) -> bool:
    """RFC 9162 section 2.1.4.2."""
    if m == n:
        return old == new and not proof
    if m == 0 or m > n or not proof:
        return False
    if m & (m - 1) == 0:          # m is a power of two
        proof = [old] + proof
    fn, sn = m - 1, n - 1
    while fn & 1:
        fn >>= 1
        sn >>= 1
    fr = sr = proof[0]
    for c in proof[1:]:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            fr = node(c, fr)
            sr = node(c, sr)
            if not fn & 1:
                while fn and not fn & 1:
                    fn >>= 1
                    sn >>= 1
        else:
            sr = node(sr, c)
        fn >>= 1
        sn >>= 1
    return fr == old and sr == new and sn == 0
