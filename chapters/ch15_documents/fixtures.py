"""Synthetic document set for Chapter 15. All names, EINs and SSN digits
are invented; the Carter figures match the Chapter 9 return."""
from levy.core.money import D
from levy.documents.synth import w2_from_pay, PayStub

CORWIN = ("35-7718204", "Corwin Pharmaceuticals Inc",
          "1200 Meridian St, Indianapolis IN 46204")
TESSELLATE = ("47-2210583", "Tessellate Software Inc",
              "88 Monument Cir, Indianapolis IN 46204")
LAKEVIEW = ("35-4418702", "Lakeview Bakery LLC",
            "2210 Broadway, Fort Wayne IN 46807")
HOME = "14 Wren Ct, Carmel IN 46032"


def carter_w2s():
    emily = w2_from_pay(*CORWIN, "4471", "Emily R Carter", HOME,
                        "127000", "8400", "0", "17950.00", "0.03", "0.0110")
    james = w2_from_pay(*TESSELLATE, "9032", "James T Carter", HOME,
                        "206410", "23500", "0", "26811.40", "0.03", "0.0110",
                        box14="RSU 38410.00")
    return {"emily": emily, "james": james}


def carter_stubs():
    return {
        "emily": PayStub(CORWIN[1], "Emily R Carter", "2025-12-26",
                         D("127000.00"), D("8400.00"), D("0"), D("17950.00"),
                         D("7874.00"), D("1841.50"), CORWIN[0], "4471",
                         D("3558.00"), D("1304.60")),
        "james": PayStub(TESSELLATE[1], "James T Carter", "2025-12-31",
                         D("206410.00"), D("23500.00"), D("0"), D("26811.40"),
                         D("10918.20"), D("3050.64"), TESSELLATE[0], "9032",
                         D("5487.30"), D("2012.01")),
    }


# Lakeview staff (gross, 401(k), section 125, federal withheld)
_STAFF = [
    ("1187", "Maya L Torres", "640 Rockhill St, Fort Wayne IN 46802",
     "72000", "2160", "0", "6534.84"),
    ("5520", "Priya N Shah", "31 Elm Ridge Dr, Fort Wayne IN 46804",
     "48360", "1450.80", "1820", "3118.44"),
    ("2093", "Luis A Ortega", "905 Kinsmoor Ave, Fort Wayne IN 46807",
     "51240", "0", "1820", "3742.10"),
    ("7741", "Hannah J Brooks", "12 Pemberton Ln, Fort Wayne IN 46805",
     "31850", "0", "0", "1288.56"),
    ("3306", "Dev K Malik", "4417 S Calhoun St, Fort Wayne IN 46807",
     "36400", "728", "0", "1911.20"),
    ("6658", "Grace S Kim", "77 Spy Run Ave, Fort Wayne IN 46805",
     "14720", "0", "0", "312.00"),
]


def lakeview_w2s():
    out = {}
    for ssn4, name, addr, g, k, s125, fed in _STAFF:
        out[name.split()[0].lower()] = w2_from_pay(
            *LAKEVIEW, ssn4, name, addr, g, k, s125, fed, "0.03", "0.0159")
    return out


def all_w2s():
    return {**carter_w2s(), **lakeview_w2s()}


def lakeview_register():
    """Year-end YTD rows from the payroll Ashgrove runs for Lakeview
    (Chapter 8), shaped like a final pay stub."""
    out, w2s = {}, lakeview_w2s()
    for ssn4, name, addr, g, k, s125, fed in _STAFF:
        key = name.split()[0].lower()
        w = w2s[key]
        out[key] = PayStub(w.employer_name, w.employee_name, "2025-12-26",
                           D(g), D(k), D(s125), D(fed), w.ss_tax,
                           w.medicare_tax, w.employer_ein, ssn4,
                           w.state_withholding, w.local_withholding)
    return out


def all_stubs():
    return {**carter_stubs(), **lakeview_register()}
