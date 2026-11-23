"""Twelve synthetic SST F0003 certificates sent to Northbridge
Components (Grand Rapids, Michigan). All names and numbers are
invented. Each has the true fields, the sale it is offered for, and
the rendered text a PDF reader would produce. Eight carry one
planted defect; four are clean."""
from datetime import date
from levy.indirect.certificates import CertificateFields as CF

SELLER = "Northbridge Components Inc, Grand Rapids MI"


def C(**kw):
    base = dict(purchaser="", purchaser_address="", seller=SELLER,
                business_type="08", reason="G", signed=True,
                state_ids={})
    base.update(kw)
    return CF(**base)


CERTS = [
 # id, fields, sale state, claimed reason, planted defect or None
 ("C01", C(purchaser="Hoosier Industrial Supply LLC",
           purchaser_address="4410 W 86th St, Indianapolis IN 46268",
           state_ids={"IN": "0031207458"},
           date_signed=date(2027, 2, 3)), "IN", "resale", None),
 ("C02", C(purchaser="Buckeye Bearing Supply Co",
           purchaser_address="900 Kinnear Rd, Columbus OH 43212",
           state_ids={"OH": "25-114490"},
           date_signed=date(2027, 1, 18)), "OH", "resale", None),
 ("C03", C(purchaser="Lakeshore Drives LLC",
           purchaser_address="77 Harbor Ave, Muskegon MI 49440",
           state_ids={"MI": "38-2297711"}, signed=False,
           date_signed=date(2027, 2, 11)), "MI", "resale",
  "unsigned paper certificate"),
 ("C04", C(purchaser="Wabash Motion Parts Inc",
           purchaser_address="12 Canal St, Lafayette IN 47901",
           state_ids={"OH": "25-880102"},
           date_signed=date(2027, 2, 20)), "IN", "resale",
  "no ID number for IN"),
 ("C05", C(purchaser="Maumee Gear Works",
           purchaser_address="3300 Front St, Toledo OH 43605",
           reason="I", business_type="02",
           state_ids={"OH": "25-330417"},
           date_signed=date(2027, 1, 7)), "OH", "resale",
  "reason I does not fit resale"),
 ("C06", C(purchaser="Kalamazoo Conveyor Services",
           purchaser_address="", state_ids={"MI": "38-1150093"},
           date_signed=date(2027, 2, 2)), "MI", "resale",
  "purchaser address missing"),
 ("C07", C(purchaser="Fort Wayne Power Transmission",
           purchaser_address="1801 Coliseum Blvd, Fort Wayne IN "
           "46805", single_purchase=True, invoice_number="",
           state_ids={"IN": "0049912310"},
           date_signed=date(2027, 3, 1)), "IN", "resale",
  "single purchase without invoice"),
 ("C08", C(purchaser="Great Lakes Robotics Inc",
           purchaser_address="45 Industrial Pkwy, Saginaw MI 48601",
           state_ids={"MI": "38-6620148"}, electronic=True,
           signed=False, date_signed=date(2027, 2, 25)), "MI",
  "resale", None),
 ("C09", C(purchaser="Ohio Valley Drives",
           purchaser_address="210 Water St, Marietta OH 45750",
           state_ids={"OH": "No ID required"},
           date_signed=date(2027, 1, 29)), "OH", "resale",
  "resale requires an ID number"),
 ("C10", C(purchaser="Elkhart Fluid Power LLC",
           purchaser_address="600 Johnson St, Elkhart IN 46516",
           reason="L", reason_detail="", business_type="20",
           state_ids={"IN": "0057781204"},
           date_signed=date(2027, 2, 9)), "IN", "other",
  "reason L not explained"),
 ("C11", C(purchaser="Traverse Bay Automation",
           purchaser_address="88 Cass St, Traverse City MI 49684",
           single_purchase=True, invoice_number="PO-77821",
           state_ids={"MI": "38-4471902"},
           date_signed=date(2027, 3, 4)), "MI", "resale", None),
 ("C12", C(purchaser="Hamilton County Highway Dept",
           purchaser_address="1717 E Pleasant St, Noblesville IN "
           "46060", reason="B", reason_detail="",
           business_type="18", state_ids={"IN": "No ID required"},
           date_signed=date(2027, 2, 16)), "IN",
  "state or local government", "reason B needs a name"),
]


def render(cid, c: CF) -> str:
    box = lambda on: "[X]" if on else "[ ]"
    ids = "\n".join(f"  {st}  {v}" for st, v in c.state_ids.items())
    sig = ("/s/ (electronic submission)" if c.electronic else
           ("signature: J. Purchaser" if c.signed else
            "signature: ________________"))
    return f"""STREAMLINED SALES AND USE TAX AGREEMENT
CERTIFICATE OF EXEMPTION   ref {cid}
1. {box(c.single_purchase)} Single purchase certificate
   Invoice/purchase order #: {c.invoice_number or '__________'}
2. Purchaser: {c.purchaser}
   Address: {c.purchaser_address or '_________________________'}
   Seller: {c.seller}
3. Type of business (number): {c.business_type}
4. Reason for exemption (letter): {c.reason}
   Name / explanation: {c.reason_detail or '______________'}
5. Exemption ID numbers by state:
{ids}
6. {sig}    Date: {c.date_signed.isoformat() if c.date_signed else ''}
"""
