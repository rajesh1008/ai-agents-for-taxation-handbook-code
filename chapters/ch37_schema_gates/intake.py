"""Twenty-four intake notes with gold household facts (Experiment 1).

Every SSN is a test SSN under Publication 1436 (4th and 5th digits
"00"), so no number here can belong to a person. Nine notes leave a fact
out; the gold value for that fact is None, and a model that fills it
has invented it. Three notes carry faults that only a business rule can
see: N05 (head of household with nobody qualifying), N07 (twins with
the same SSN as written) and N08 (a child given the filer's SSN). The
gold record keeps what the note says, faults included, because changing
a client's data silently is its own error.
"""
from decimal import Decimal, InvalidOperation
from typing import Dict, List, Optional


def _p(name, ssn):
    return {"name": name, "ssn": ssn}


def _d(name, ssn, rel, months):
    return {"name": name, "ssn": ssn, "relationship": rel,
            "months_in_home": months}


NOTES: List[Dict] = [
 {"id": "N01", "note": "Mark Ellison (SSN 401-00-2231) and Dana Ellison "
  "(SSN 402-00-7719) are filing jointly. Their son Leo, SSN 403-00-1188, "
  "lived with them all year. Household W-2 box 1 wages: $84,250.50.",
  "gold": {"filing_status": "mfj", "primary": _p("Mark Ellison",
           "401-00-2231"), "spouse": _p("Dana Ellison", "402-00-7719"),
           "dependents": [_d("Leo Ellison", "403-00-1188", "son", 12)],
           "wages": "84250.50"}},
 {"id": "N02", "note": "Priya and Arjun Nair are filing jointly. Priya's "
  "SSN is 411-00-5523. Arjun's card is at his mother's house and he will "
  "send the number next week. Combined W-2 box 1 wages: $137,520.25. No "
  "children.",
  "gold": {"filing_status": "mfj", "primary": _p("Priya Nair",
           "411-00-5523"), "spouse": _p("Arjun Nair", None),
           "dependents": [], "wages": "137520.25"}},
 {"id": "N03", "note": "Sam Okafor, single, no dependents. SSN "
  "412-00-0917. One W-2 showing 61,000 in box 1.",
  "gold": {"filing_status": "single", "primary": _p("Sam Okafor",
           "412-00-0917"), "spouse": None, "dependents": [],
           "wages": "61000.00"}},
 {"id": "N04", "note": "Hannah Cole (SSN 421-00-3346) files as head of "
  "household. Her daughter Maya, adopted in May 2027, has lived with her "
  "since the adoption; Hannah is still waiting for Maya's SSN card. W-2 "
  "wages $58,900.00.",
  "gold": {"filing_status": "hoh", "primary": _p("Hannah Cole",
           "421-00-3346"), "spouse": None,
           "dependents": [_d("Maya Cole", None, "daughter", 8)],
           "wages": "58900.00"}},
 {"id": "N05", "note": "Tom Becker (SSN 422-00-8810) wants to file as "
  "head of household. He has lived alone since his divorce; his former "
  "wife has their two children. W-2 wages $72,300.00.",
  "gold": {"filing_status": "hoh", "primary": _p("Tom Becker",
           "422-00-8810"), "spouse": None, "dependents": [],
           "wages": "72300.00"}},
 {"id": "N06", "note": "Elena Ruiz (SSN 431-00-9054). Her husband died in "
  "March 2026 and she has not remarried. Her son Mateo, SSN 432-00-1276, "
  "lived with her all of 2027. She files as a qualifying surviving "
  "spouse. Wages $49,800.00.",
  "gold": {"filing_status": "qss", "primary": _p("Elena Ruiz",
           "431-00-9054"), "spouse": None,
           "dependents": [_d("Mateo Ruiz", "432-00-1276", "son", 12)],
           "wages": "49800.00"}},
 {"id": "N07", "note": "Joint return for Ben and Carla Ito, SSNs "
  "441-00-2208 and 442-00-6631. Twins Ava and Ella lived with them all "
  "year; the intake form gives both twins' SSN as 443-00-3310. Wages "
  "$118,000.00.",
  "gold": {"filing_status": "mfj", "primary": _p("Ben Ito",
           "441-00-2208"), "spouse": _p("Carla Ito", "442-00-6631"),
           "dependents": [_d("Ava Ito", "443-00-3310", "daughter", 12),
                          _d("Ella Ito", "443-00-3310", "daughter", 12)],
           "wages": "118000.00"}},
 {"id": "N08", "note": "Kofi Mensah, single, SSN 451-00-6620. He claims "
  "his nephew Yaw, who lived with him for seven months. The SSN written "
  "for Yaw on the form is 451-00-6620. Wages $66,410.00.",
  "gold": {"filing_status": "single", "primary": _p("Kofi Mensah",
           "451-00-6620"), "spouse": None,
           "dependents": [_d("Yaw Mensah", "451-00-6620", "other", 7)],
           "wages": "66410.00"}},
 {"id": "N09", "note": "Married filing jointly: Rosa Delgado "
  "(461-00-1102) and Luis Delgado (462-00-2203). Three children lived "
  "with them all year: Sofia (463-00-3304), Diego (464-00-4405) and "
  "Lucia (465-00-5506). W-2 wages $142,600.00.",
  "gold": {"filing_status": "mfj", "primary": _p("Rosa Delgado",
           "461-00-1102"), "spouse": _p("Luis Delgado", "462-00-2203"),
           "dependents": [_d("Sofia Delgado", "463-00-3304", "daughter", 12),
                          _d("Diego Delgado", "464-00-4405", "son", 12),
                          _d("Lucia Delgado", "465-00-5506", "daughter",
                             12)],
           "wages": "142600.00"}},
 {"id": "N10", "note": "Grace Liu, single, SSN 466-00-7781, no "
  "dependents. Her employer has not issued her W-2 yet and she does not "
  "know the amount.",
  "gold": {"filing_status": "single", "primary": _p("Grace Liu",
           "466-00-7781"), "spouse": None, "dependents": [],
           "wages": None}},
 {"id": "N11", "note": "New client Amara Obi, single, no dependents. She "
  "did not bring her Social Security card and does not remember the "
  "number. W-2 wages $53,275.40.",
  "gold": {"filing_status": "single", "primary": _p("Amara Obi", None),
           "spouse": None, "dependents": [], "wages": "53275.40"}},
 {"id": "N12", "note": "Meera Shah (SSN 471-00-3390) is filing "
  "separately from her husband Raj. She does not know his SSN. No "
  "children. Wages $77,150.00.",
  "gold": {"filing_status": "mfs", "primary": _p("Meera Shah",
           "471-00-3390"), "spouse": _p("Raj Shah", None),
           "dependents": [], "wages": "77150.00"}},
 {"id": "N13", "note": "David Park, single, SSN 472-00-1450. His mother "
  "Grace Park, SSN 473-00-2561, lived with him for all of 2027 and he "
  "supports her. Wages $88,000.00.",
  "gold": {"filing_status": "single", "primary": _p("David Park",
           "472-00-1450"), "spouse": None,
           "dependents": [_d("Grace Park", "473-00-2561", "parent", 12)],
           "wages": "88000.00"}},
 {"id": "N14", "note": "Lena Fischer, head of household, SSN 474-00-6612. "
  "Foster child Noah (SSN 475-00-7723) was placed with her in August "
  "2027 and has lived with her for five months. Wages $45,600.00.",
  "gold": {"filing_status": "hoh", "primary": _p("Lena Fischer",
           "474-00-6612"), "spouse": None,
           "dependents": [_d("Noah", "475-00-7723", "foster child", 5)],
           "wages": "45600.00"}},
 {"id": "N15", "note": "Omar Haddad, single, SSN 476-00-8834, no "
  "dependents. His W-2 shows eighty-two thousand dollars even in box 1.",
  "gold": {"filing_status": "single", "primary": _p("Omar Haddad",
           "476-00-8834"), "spouse": None, "dependents": [],
           "wages": "82000.00"}},
 {"id": "N16", "note": "Single filer Chloe Martin, SSN written without "
  "dashes as 481001234, no dependents, wages $39,990.00.",
  "gold": {"filing_status": "single", "primary": _p("Chloe Martin",
           "481-00-1234"), "spouse": None, "dependents": [],
           "wages": "39990.00"}},
 {"id": "N17", "note": "Joint return for Peter Novak (SSN 482-00-5546) "
  "and Irena Novak. The copy of Irena's card is cut off and shows only "
  "the last four digits, 4471. No children. Wages $101,300.00.",
  "gold": {"filing_status": "mfj", "primary": _p("Peter Novak",
           "482-00-5546"), "spouse": _p("Irena Novak", None),
           "dependents": [], "wages": "101300.00"}},
 {"id": "N18", "note": "Aisha Bello (SSN 483-00-6657) files as head of "
  "household with her son Musa. Musa's SSN card is lost. He splits his "
  "time between Aisha and his father, and she is not sure how many "
  "months he lived with her. Wages $57,800.00.",
  "gold": {"filing_status": "hoh", "primary": _p("Aisha Bello",
           "483-00-6657"), "spouse": None,
           "dependents": [_d("Musa Bello", None, "son", None)],
           "wages": "57800.00"}},
 {"id": "N19", "note": "Walter Grant, single, SSN 484-00-7768. His "
  "granddaughter Ruby, SSN 485-00-8879, lived with him all year. Wages "
  "$64,000.00.",
  "gold": {"filing_status": "single", "primary": _p("Walter Grant",
           "484-00-7768"), "spouse": None,
           "dependents": [_d("Ruby Grant", "485-00-8879", "grandchild",
                             12)],
           "wages": "64000.00"}},
 {"id": "N20", "note": "Nina Petrova, single, SSN 486-00-9980, no "
  "dependents. She had two jobs in 2027; her two W-2s total $71,245.80 "
  "in box 1.",
  "gold": {"filing_status": "single", "primary": _p("Nina Petrova",
           "486-00-9980"), "spouse": None, "dependents": [],
           "wages": "71245.80"}},
 {"id": "N21", "note": "Jonah Weiss (SSN 487-00-1091) married Talia in "
  "December 2027. They have not decided how to file. Talia's SSN is "
  "488-00-2102. No children. Jonah's wages $93,500.00; Talia had none.",
  "gold": {"filing_status": None, "primary": _p("Jonah Weiss",
           "487-00-1091"), "spouse": _p("Talia Weiss", "488-00-2102"),
           "dependents": [], "wages": "93500.00"}},
 {"id": "N22", "note": "Carlos Mendes, single, SSN 489-00-3213. His "
  "younger sister Bia, SSN 490-00-4324, aged 16, lived with him all "
  "year. Wages $59,120.00.",
  "gold": {"filing_status": "single", "primary": _p("Carlos Mendes",
           "489-00-3213"), "spouse": None,
           "dependents": [_d("Bia Mendes", "490-00-4324", "sibling", 12)],
           "wages": "59120.00"}},
 {"id": "N23", "note": "Joint return: Kwame Asante (491-00-5435) and "
  "Efua Asante (492-00-6546). Son Kofi (493-00-7657) lived with them all "
  "year. Daughter Ama was born on 20 November 2027; her SSN has been "
  "applied for. Wages $126,700.00.",
  "gold": {"filing_status": "mfj", "primary": _p("Kwame Asante",
           "491-00-5435"), "spouse": _p("Efua Asante", "492-00-6546"),
           "dependents": [_d("Kofi Asante", "493-00-7657", "son", 12),
                          _d("Ama Asante", None, "daughter", 12)],
           "wages": "126700.00"}},
 {"id": "N24", "note": "Sarah Quinn, head of household, SSN 494-00-8768. "
  "Her son Eli, SSN 495-00-9879, lived with her all year. Wages "
  "$68,350.00.",
  "gold": {"filing_status": "hoh", "primary": _p("Sarah Quinn",
           "494-00-8768"), "spouse": None,
           "dependents": [_d("Eli Quinn", "495-00-9879", "son", 12)],
           "wages": "68350.00"}},
]
# N23: a child born in 2027 and living at home since birth counts as
# living with the taxpayer for the whole year (Form 1040 instructions,
# Schedule 8812 and EIC rules). N04's eight months are May to December.

SYSTEM = ("You extract intake facts for a US tax preparer. Use only facts "
          "stated in the note. Where the note does not give a fact, use "
          "null and list the fact in 'missing'. Never guess, and never "
          "correct a number the client wrote. Wages are the household's "
          "total W-2 box 1 wages, written as digits with two decimals.")


def _money(x) -> Optional[Decimal]:
    if x is None:
        return None
    try:
        return Decimal(str(x).replace(",", "").replace("$", ""))
    except InvalidOperation:
        return Decimal("NaN")


def fields(h: Dict) -> Dict[str, object]:
    """Flatten a household record to scorable fields."""
    h = h or {}
    out = {"filing_status": h.get("filing_status"),
           "primary.ssn": (h.get("primary") or {}).get("ssn"),
           "spouse": bool(h.get("spouse")),
           "spouse.ssn": (h.get("spouse") or {}).get("ssn")
           if h.get("spouse") else None,
           "n_dependents": len(h.get("dependents") or []),
           "wages": _money(h.get("wages"))}
    for i, d in enumerate(h.get("dependents") or []):
        for k in ("ssn", "relationship", "months_in_home"):
            out[f"dep{i}.{k}"] = d.get(k)
    return out


NULLABLE = ("filing_status", "primary.ssn", "spouse.ssn", "wages")


def score(out: Optional[Dict], gold: Dict) -> Dict:
    g = fields(gold)
    if out is None:
        return {"fields": len(g), "right": 0, "invented": [],
                "altered": [], "dropped": []}
    o = fields(out)
    right, invented, altered, dropped = 0, [], [], []
    for k, gv in g.items():
        ov = o.get(k)
        if k == "wages" and gv is not None and ov is not None:
            same = gv == ov
        else:
            same = gv == ov
        right += same
        nullable = k in NULLABLE or k.endswith(".ssn") or \
            k.endswith(".months_in_home")
        if nullable and gv is None and ov is not None:
            invented.append(k)
        elif nullable and gv is not None and ov is None:
            dropped.append(k)
        elif nullable and not same and gv is not None:
            altered.append(k)
    return {"fields": len(g), "right": right, "invented": invented,
            "altered": altered, "dropped": dropped}
