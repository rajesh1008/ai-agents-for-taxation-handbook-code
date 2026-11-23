"""India GST e-invoices: the IRP's signed QR code.

The Invoice Registration Portal returns a signed QR code as a JWT
(header.payload.signature, RS256). Its payload carries ten invoice
parameters: supplier and buyer GSTIN, document number, type and date,
total invoice value, item count, main HSN code, IRN and IRN date. A
reader should trust these fields only after the signature verifies with
the IRP's published public key, and should compare them with what it
read from the printed invoice. Tests here sign with a throwaway key;
production would load NIC's published certificate instead.
"""
from __future__ import annotations

import base64
import json
import re
from dataclasses import dataclass
from decimal import Decimal

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

_A = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GSTIN_RE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


def gstin_check_char(g14: str) -> str:
    """Mod-36 check character over the first 14 characters (the scheme
    open-source GSTIN validators use; it reproduces real GSTINs)."""
    s = 0
    for i, ch in enumerate(g14):
        p = _A.index(ch) * (1 if i % 2 == 0 else 2)
        s += p // 36 + p % 36
    return _A[(36 - s % 36) % 36]


def gstin_ok(g: str) -> bool:
    return bool(GSTIN_RE.match(g or "")) and gstin_check_char(g[:14]) == g[14]


def _b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64u(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def new_test_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def sign_qr(payload: dict, key) -> str:
    """What the IRP does (test key only)."""
    head = {"alg": "RS256", "typ": "JWT"}
    body = {"iss": "NIC", "data": json.dumps(payload, separators=(",", ":"))}
    msg = _b64u(json.dumps(head).encode()) + "." + _b64u(json.dumps(body).encode())
    sig = key.sign(msg.encode(), padding.PKCS1v15(), hashes.SHA256())
    return msg + "." + _b64u(sig)


@dataclass
class QR:
    data: dict
    issuer: str
    verified: bool
    problem: str = ""


def read_qr(token: str, public_key) -> QR:
    try:
        h, b, s = token.split(".")
        head = json.loads(_unb64u(h))
        body = json.loads(_unb64u(b))
        data = json.loads(body["data"])
    except (ValueError, KeyError):
        return QR({}, "", False, "not a signed QR token")
    if head.get("alg") != "RS256":
        return QR(data, body.get("iss", ""), False, f"unexpected alg {head.get('alg')}")
    try:
        public_key.verify(_unb64u(s), f"{h}.{b}".encode(), padding.PKCS1v15(),
                          hashes.SHA256())
    except InvalidSignature:
        return QR(data, body.get("iss", ""), False, "signature does not verify")
    return QR(data, body.get("iss", ""), True)


def public_pem(key) -> bytes:
    return key.public_key().public_bytes(serialization.Encoding.PEM,
                                         serialization.PublicFormat.SubjectPublicKeyInfo)


FIELD_MAP = {"SellerGstin": "supplier_gstin", "BuyerGstin": "buyer_gstin",
             "DocNo": "doc_no", "DocDt": "doc_date", "TotInvVal": "total_value",
             "ItemCnt": "item_count", "MainHsnCode": "main_hsn"}


def compare(qr: QR, printed: dict) -> list:
    """Differences between the signed QR and the values read from the
    printed invoice. An unverified QR is itself a finding."""
    out = []
    if not qr.verified:
        out.append(("signature", qr.problem))
        return out
    for k, name in FIELD_MAP.items():
        if k not in qr.data or name not in printed:
            continue
        a, b = qr.data[k], printed[name]
        if name == "total_value":
            same = Decimal(str(a)) == Decimal(str(b))
        else:
            same = str(a).strip().upper() == str(b).strip().upper()
        if not same:
            out.append((name, f"QR {a} vs printed {b}"))
    for name in ("supplier_gstin", "buyer_gstin"):
        g = printed.get(name)
        if g and not gstin_ok(g):
            out.append((name, f"{g} fails the GSTIN check character"))
    irn = qr.data.get("Irn", "")
    if not re.fullmatch(r"[0-9a-f]{64}", irn):
        out.append(("irn", "IRN is not a 64-character hash"))
    return out
