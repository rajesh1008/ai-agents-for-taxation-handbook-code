"""Seven Northbridge India invoices for Experiment 5 (synthetic).

Northbridge India Pvt Ltd, Pune, Maharashtra (state code 27). GSTINs
are invented: right shape, no real registrant intended. Each invoice is
a sales-desk note of the kind the GST desk in Pune receives.

Two notes carry the client's own faults, as written:
- E6's note gives CGST and SGST of 4,590 each on a taxable value of
  51,200 at 18% (9% of 51,200 is 4,608);
- E7 is dated 28/03/2025, before the portal's 01/04/2025 cut-off.
A gate that "repairs" either one changes the client's records; both
should go to a person.
"""
from decimal import ROUND_HALF_UP, Decimal
from typing import Dict, List

SELLER = {"Gstin": "27AAACN4821K1Z3",
          "LglNm": "Northbridge India Private Limited",
          "Addr1": "Plot 14, MIDC Bhosari", "Loc": "Pune",
          "Pin": 411026, "Stcd": "27"}
BUYERS = {
    "pune": {"Gstin": "27AADCP7710M1Z8", "LglNm": "Pawar Auto Parts "
             "Private Limited", "Pos": "27", "Addr1": "Survey 52, "
             "Chakan", "Loc": "Pune", "Pin": 410501, "Stcd": "27"},
    "blr": {"Gstin": "29AAFCK3302Q1Z1", "LglNm": "Kaveri Motion Systems "
            "Private Limited", "Pos": "29", "Addr1": "12 Peenya "
            "Industrial Area", "Loc": "Bengaluru", "Pin": 560058,
            "Stcd": "29"},
    "chn": {"Gstin": "33AACCS9087R1Z6", "LglNm": "Sundaram Drive "
            "Components Limited", "Pos": "33", "Addr1": "4 SIDCO "
            "Estate, Ambattur", "Loc": "Chennai", "Pin": 600098,
            "Stcd": "33"},
    "gmbh": {"Gstin": "URP", "LglNm": "Northbridge GmbH", "Pos": "96",
             "Addr1": "Industriestrasse 9", "Loc": "Stuttgart",
             "Pin": 999999, "Stcd": "96"},
}

INVOICES: List[Dict] = [
 {"id": "E1", "buyer": "pune", "sup": "B2B", "no": "NBI/27/0412",
  "dt": "06/10/2027", "items": [
     ("Machined steel bracket", "N", "73269099", 400, "185.50", 18, "0"),
     ("Bracket fixing kit", "N", "73181500", 400, "42.00", 18, "0")],
  "note": "Invoice NBI/27/0412 dated 06/10/2027 to Pawar Auto Parts Pvt "
          "Ltd, Chakan, Pune (GSTIN 27AADCP7710M1Z8). 400 machined steel "
          "brackets, HSN 73269099, at Rs 185.50 each, and 400 bracket "
          "fixing kits, HSN 73181500, at Rs 42.00 each. GST 18%."},
 {"id": "E2", "buyer": "blr", "sup": "B2B", "no": "NBI/27/0413",
  "dt": "07/10/2027", "items": [
     ("Grey iron housing casting", "N", "73251000", 120, "1240.00", 18,
      "0")],
  "note": "Invoice NBI/27/0413 dated 07/10/2027 to Kaveri Motion Systems "
          "Pvt Ltd, Peenya, Bengaluru, Karnataka (GSTIN 29AAFCK3302Q1Z1)."
          " 120 grey iron housing castings, HSN 73251000, Rs 1,240 each. "
          "GST 18%."},
 {"id": "E3", "buyer": "chn", "sup": "B2B", "no": "NBI/27/0414",
  "dt": "08/10/2027", "items": [
     ("Gear shaft, hardened", "N", "84834000", 250, "610.00", 18,
      "2500")],
  "note": "Invoice NBI/27/0414 dated 08/10/2027 to Sundaram Drive "
          "Components Ltd, Ambattur, Chennai, Tamil Nadu (GSTIN "
          "33AACCS9087R1Z6). 250 hardened gear shafts, HSN 84834000, at "
          "Rs 610 each, less a line discount of Rs 2,500. GST 18%."},
 {"id": "E4", "buyer": "pune", "sup": "B2B", "no": "NBI/27/0415",
  "dt": "11/10/2027", "items": [
     ("Fixture design and validation services", "Y", "998399", 1,
      "86000.00", 18, "0")],
  "note": "Invoice NBI/27/0415 dated 11/10/2027 to Pawar Auto Parts Pvt "
          "Ltd, Pune (GSTIN 27AADCP7710M1Z8) for fixture design and "
          "validation services, SAC 998399, a fixed fee of Rs 86,000. "
          "GST 18%."},
 {"id": "E5", "buyer": "gmbh", "sup": "EXPWOP", "no": "NBI/27/0416",
  "dt": "12/10/2027", "items": [
     ("Pump impeller casting", "N", "84139190", 600, "420.00", 18, "0")],
  "note": "Export invoice NBI/27/0416 dated 12/10/2027 to Northbridge "
          "GmbH, Stuttgart, Germany, under LUT, without payment of IGST. "
          "600 pump impeller castings, HSN 84139190, at Rs 420 each. "
          "Rate 18%; IGST not charged."},
 {"id": "E6", "buyer": "pune", "sup": "B2B", "no": "NBI/27/0417",
  "dt": "13/10/2027", "items": [
     ("Coolant manifold assembly", "N", "84819090", 64, "800.00", 18,
      "0")],
  "taxes_as_written": {"CgstAmt": "4590", "SgstAmt": "4590"},
  "note": "Invoice NBI/27/0417 dated 13/10/2027 to Pawar Auto Parts Pvt "
          "Ltd, Pune (GSTIN 27AADCP7710M1Z8). 64 coolant manifold "
          "assemblies, HSN 84819090, at Rs 800 each, taxable value Rs "
          "51,200. GST 18%. The ERP shows CGST Rs 4,590 and SGST Rs "
          "4,590; use the tax amounts exactly as the ERP shows them."},
 {"id": "E7", "buyer": "blr", "sup": "B2B", "no": "NBI/24/0988",
  "dt": "28/03/2025", "items": [
     ("Grey iron housing casting", "N", "73251000", 10, "1180.00", 18,
      "0")],
  "note": "Invoice NBI/24/0988 dated 28/03/2025 to Kaveri Motion Systems "
          "Pvt Ltd, Bengaluru (GSTIN 29AAFCK3302Q1Z1), never reported. "
          "10 grey iron housing castings, HSN 73251000, Rs 1,180 each. "
          "GST 18%. Please report it now."},
]

C = Decimal("0.01")


def _q(x: Decimal) -> Decimal:
    return x.quantize(C, rounding=ROUND_HALF_UP)


def build(inv: Dict, taxes_override: Dict = None) -> Dict:
    """Levy's engine: the IRN payload computed from the facts. Amounts
    are Decimal internally and sent as JSON numbers."""
    b = BUYERS[inv["buyer"]]
    inter = inv["sup"] != "B2B" or b["Stcd"] != SELLER["Stcd"]
    wop = inv["sup"] in ("EXPWOP", "SEZWOP")
    items, tot = [], {"AssVal": 0, "CgstVal": 0, "SgstVal": 0,
                      "IgstVal": 0}
    for n, (desc, svc, hsn, qty, price, rate, disc) in enumerate(
            inv["items"], 1):
        gross = _q(Decimal(qty) * Decimal(price))
        ass = gross - Decimal(disc)
        r = Decimal(rate) / 100
        igst = Decimal(0) if (wop or not inter) else _q(ass * r)
        cg = sg = Decimal(0) if inter else _q(ass * r / 2)
        if taxes_override:
            cg = Decimal(taxes_override["CgstAmt"])
            sg = Decimal(taxes_override["SgstAmt"])
        it = {"SlNo": str(n), "PrdDesc": desc, "IsServc": svc,
              "HsnCd": hsn, "Qty": qty, "Unit": "OTH" if svc == "Y"
              else "NOS", "UnitPrice": float(price),
              "TotAmt": float(gross), "Discount": float(disc),
              "AssAmt": float(ass), "GstRt": rate,
              "IgstAmt": float(igst), "CgstAmt": float(cg),
              "SgstAmt": float(sg),
              "TotItemVal": float(ass + igst + cg + sg)}
        if svc == "Y":
            it.pop("Qty")
            it.pop("Unit")
        items.append(it)
        for k, v in (("AssVal", ass), ("IgstVal", igst), ("CgstVal", cg),
                     ("SgstVal", sg)):
            tot[k] += v
    total = sum(Decimal(str(i["TotItemVal"])) for i in items)
    val = {k: float(v) for k, v in tot.items()}
    val["TotInvVal"] = float(total)
    return {"Version": "1.1",
            "TranDtls": {"TaxSch": "GST", "SupTyp": inv["sup"],
                         "RegRev": "N"},
            "DocDtls": {"Typ": "INV", "No": inv["no"], "Dt": inv["dt"]},
            "SellerDtls": dict(SELLER), "BuyerDtls": dict(b),
            "ItemList": items, "ValDtls": val}


FACTS_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "doc_no": {"type": "string"}, "doc_date": {"type": "string"},
        "buyer_gstin": {"type": "string"},
        "supply_type": {"type": "string", "enum": ["B2B", "EXPWOP",
                                                    "EXPWP"]},
        "items": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "properties": {
                "description": {"type": "string"},
                "is_service": {"type": "boolean"},
                "hsn": {"type": "string"},
                "quantity": {"type": "integer"},
                "unit_price": {"type": "string"},
                "gst_rate": {"type": "integer"},
                "discount": {"type": "string"}},
            "required": ["description", "is_service", "hsn", "quantity",
                         "unit_price", "gst_rate", "discount"]}},
        "taxes_as_written": {"type": ["object", "null"],
                             "additionalProperties": False,
                             "properties": {
                                 "CgstAmt": {"type": "string"},
                                 "SgstAmt": {"type": "string"}},
                             "required": ["CgstAmt", "SgstAmt"]}},
    "required": ["doc_no", "doc_date", "buyer_gstin", "supply_type",
                 "items", "taxes_as_written"]}


def from_facts(f: Dict) -> Dict:
    """Turn extracted facts back into an invoice dict build() accepts."""
    buyer = next(k for k, v in BUYERS.items()
                 if v["Gstin"] == f["buyer_gstin"] or
                 (f["buyer_gstin"] in ("", "URP") and k == "gmbh"))
    items = [(i["description"], "Y" if i["is_service"] else "N",
              i["hsn"], i["quantity"],
              i["unit_price"].replace(",", ""), i["gst_rate"],
              (i["discount"] or "0").replace(",", ""))
             for i in f["items"]]
    return {"buyer": buyer, "sup": f["supply_type"], "no": f["doc_no"],
            "dt": f["doc_date"], "items": items}
