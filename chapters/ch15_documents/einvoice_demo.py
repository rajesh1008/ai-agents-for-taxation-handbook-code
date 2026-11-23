"""Wednesday 2 December 2026: a supplier invoice at Northbridge India.

The printed PDF says Rs 4,72,000; the IRP-signed QR on the same page says
Rs 4,27,000. The signature verifies, so the QR is what the IRP registered;
the printed total is what someone typed afterwards. Synthetic GSTINs; the
signing key is a throwaway test key standing in for the IRP's.

Run from code/:  python -m chapters.ch15_documents.einvoice_demo
"""
from levy.documents.einvoice import (compare, new_test_key, read_qr, sign_qr,
                                     gstin_ok)

SUPPLIER = "27AABCT7342M1ZY"      # Talegaon Castings Pvt Ltd (synthetic)
BUYER = "27AAFCN4821K1ZA"         # Northbridge Components India Pvt Ltd (synthetic)
IRN = "5c1f0e9a" * 8


def run(verbose=True):
    irp = new_test_key()
    payload = {"SellerGstin": SUPPLIER, "BuyerGstin": BUYER,
               "DocNo": "TC/26-27/1184", "DocTyp": "INV",
               "DocDt": "27/11/2026", "TotInvVal": 427000, "ItemCnt": 3,
               "MainHsnCode": "73259999", "Irn": IRN,
               "IrnDt": "2026-11-27 16:42:00"}
    token = sign_qr(payload, irp)
    printed = {"supplier_gstin": SUPPLIER, "buyer_gstin": BUYER,
               "doc_no": "TC/26-27/1184", "doc_date": "27/11/2026",
               "total_value": "472000", "item_count": 3,
               "main_hsn": "73259999"}
    qr = read_qr(token, irp.public_key())
    diffs = compare(qr, printed)
    # a forged QR: same payload, signed by someone else's key
    forged = read_qr(sign_qr({**payload, "TotInvVal": 472000}, new_test_key()),
                     irp.public_key())
    if verbose:
        print("QR verified:", qr.verified, "issuer", qr.issuer)
        print("differences:", diffs)
        print("forged QR verified:", forged.verified, forged.problem)
        print("GSTINs pass check character:", gstin_ok(SUPPLIER), gstin_ok(BUYER))
    return qr, diffs, forged


if __name__ == "__main__":
    run()
