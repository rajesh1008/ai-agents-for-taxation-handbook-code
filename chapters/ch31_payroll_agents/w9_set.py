"""Twelve W-9s from Casa Reyes's vendors, July 2027, and a synthetic table of IRS records.

Synthetic names and numbers. The IRS-records table stands in for TIN Matching, which runs
only inside IRS e-Services (levy.payroll.tinmatch explains the simulation). GOLD is what
the W-9 rules give for each form; TIN Matching then finds what no reader of the form can.

Run from code/:  python -m chapters.ch31_payroll_agents.w9_set
"""
from levy.payroll.tinmatch import W9, payee_record, simulate_match

W9S = [
    W9("W01", "Maria Delgado", "Delgado Cleaning", "individual", "471-38-2096", "ssn"),
    W9("W02", "Raj Patel", "Fort Wayne Refrigeration LLC", "disregarded", "35-2871046",
       "ein"),
    W9("W03", "Summit Produce Inc", "", "c_corporation", "35-1190457", "ein", "5"),
    W9("W04", "Barker & Moss PC", "", "c_corporation", "35-2204918", "ein", "",
       "attorney"),
    W9("W05", "The Grill Doctors LLC", "", "llc_s", "35-2659310", "ein"),
    W9("W06", "Luis Ramirez", "", "individual", "418-62-7539", "ssn"),
    W9("W07", "", "Hernandez Landscaping", "individual", "462-15-8830", "ssn"),
    W9("W08", "Kowalski Electric LLC", "", "llc_p", "35-2417785", "ein"),
    W9("W09", "Ana Torres", "Sweet Ana's Bakery", "individual", "35-2930164", "ein"),
    W9("W10", "Ruth Hale", "Wells Street Properties LLC", "disregarded", "455-20-6187",
       "ssn", "", "rent"),
    W9("W11", "Fort Wayne Linen Service Inc", "", "c_corporation", "35-1048862", "ein"),
    W9("W12", "Daniel O'Brien", "O'Brien Music", "individual", "433-71-0952", "ssn"),
]

# TIN -> (type, stored name control). W02's EIN belongs to the LLC, not to Raj Patel;
# W06's SSN was keyed with two digits transposed on the W-9 (the issued one differs);
# W09's EIN was issued to Ana Torres as a sole proprietor.
IRS = {
    "471382096": ("ssn", "DELG"), "352871046": ("ein", "FORT"),
    "351190457": ("ein", "SUMM"), "352204918": ("ein", "BARK"),
    "352659310": ("ein", "GRIL"), "418627359": ("ssn", "RAMI"),
    "462158830": ("ssn", "HERN"), "352417785": ("ein", "KOWA"),
    "352930164": ("ein", "TORR"), "455206187": ("ssn", "HALE"),
    "351048862": ("ein", "FORT"), "433710952": ("ssn", "OBRI"),
}

GOLD = {   # name for the 1099, TIN type, form if paid over the threshold, problem?
    "W01": ("Maria Delgado", "ssn", "1099-NEC", False),
    "W02": ("Raj Patel", "ein", "1099-NEC", True),   # disregarded LLC's own EIN given
    "W03": ("Summit Produce Inc", "ein", None, False),
    "W04": ("Barker & Moss PC", "ein", "1099-NEC", False),
    "W05": ("The Grill Doctors LLC", "ein", None, False),
    "W06": ("Luis Ramirez", "ssn", "1099-NEC", False),
    "W07": ("", "ssn", "1099-NEC", True),             # line 1 blank
    "W08": ("Kowalski Electric LLC", "ein", "1099-NEC", False),
    "W09": ("Ana Torres", "ein", "1099-NEC", False),
    "W10": ("Ruth Hale", "ssn", "1099-MISC", False),
    "W11": ("Fort Wayne Linen Service Inc", "ein", None, False),
    "W12": ("Daniel O'Brien", "ssn", "1099-NEC", False),
}


def w9_text(w: W9) -> str:
    boxes = {"individual": "Individual/sole proprietor", "c_corporation": "C corporation",
             "s_corporation": "S corporation", "partnership": "Partnership",
             "llc_c": "LLC, tax classification C", "llc_s": "LLC, tax classification S",
             "llc_p": "LLC, tax classification P",
             "disregarded": "Individual/sole proprietor (single-member LLC, disregarded)"}
    tin = (f"Social security number: {w.tin}" if w.tin_type == "ssn"
           else f"Employer identification number: {w.tin}")
    note = {"attorney": "Services: legal", "rent": "Services: lease of retail space"}
    return (f"Form W-9 ({w.id})\n1 Name of entity/individual: {w.line1}\n"
            f"2 Business name/disregarded entity name: {w.line2}\n"
            f"3a Federal tax classification: {boxes[w.classification]}\n"
            f"4 Exempt payee code: {w.exempt_payee_code}\nPart I TIN: {tin}\n"
            f"{note.get(w.category, 'Services: general')}\n")


def run(verbose=True):
    out = []
    for w in W9S:
        rec = payee_record(w)
        individual = w.classification in ("individual", "disregarded")
        code = simulate_match(IRS, rec["name"], rec["tin"], rec["tin_type"], individual)
        out.append((w.id, rec["name"], rec["form_if_over_threshold"], rec["problems"], code))
        if verbose:
            print(w.id, f"{rec['name']:30s}", rec["form_if_over_threshold"], rec["problems"],
                  "TIN match", code)
    return out


if __name__ == "__main__":
    run()
