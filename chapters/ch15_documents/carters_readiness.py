"""Thursday 3 December 2026: the readiness check for the Carters' 2026
return, run against two imagined snapshots of the portal next February
that Julia wrote as test scenarios (including a W-2 from an employer that
is not on last year's return).

Run from code/:  python -m chapters.ch15_documents.carters_readiness
"""
from datetime import date

from levy.calendar.deadlines import next_business_day
from levy.documents.readiness import Expected, check

W2_DUE = next_business_day(date(2027, 1, 31))       # Sunday -> Mon 1 Feb
B_DUE = next_business_day(date(2027, 2, 15))        # Presidents Day -> Tue 16 Feb
STD_DUE = next_business_day(date(2027, 1, 31))      # 1099-INT/DIV/Q, 1098


def expected():
    E = Expected
    return [
        E("W-2:Corwin:Emily", "W-2", "Corwin Pharmaceuticals Inc",
          "2025 Form 1040 line 1a", str(W2_DUE)),
        E("W-2:Tessellate:James", "W-2", "Tessellate Software Inc",
          "2025 Form 1040 line 1a", str(W2_DUE)),
        E("1099-B:Fidelis", "1099-B", "Fidelis Brokerage",
          "2025 Form 8949 (RSU sales)", str(B_DUE)),
        E("1099-DA:Keystone", "1099-DA", "Keystone Exchange",
          "2025 Form 8949 box K", str(B_DUE)),
        E("1099-INT:bank", "1099-INT", "Hoosier Federal Credit Union",
          "2025 Schedule B interest", str(STD_DUE)),
        E("1099-DIV:Fidelis", "1099-DIV", "Fidelis Brokerage",
          "2025 Schedule B dividends", str(B_DUE)),
        E("1098:mortgage", "1098", "Prairie Home Lending",
          "2025 Schedule A mortgage interest", str(STD_DUE)),
        E("1099-Q:529", "1099-Q", "Indiana529 Direct",
          "2025 529 distribution", str(STD_DUE)),
        E("1098:rental", "1098", "Prairie Home Lending",
          "2025 Schedule E mortgage interest", str(STD_DUE)),
        E("RSU:vest-records", "statement", "Tessellate equity portal",
          "2025 basis adjustments on Form 8949", "on request"),
    ]


def run(verbose=True):
    exp = expected()
    snapshots = {
        date(2027, 2, 3): ({"W-2:Corwin:Emily", "W-2:Tessellate:James",
                            "1099-INT:bank", "1098:mortgage", "1098:rental",
                            "1099-Q:529", "W-2:Brightline:Emily"},
                           {"W-2:Corwin:Emily", "1099-INT:bank"}),
        date(2027, 2, 24): ({"W-2:Corwin:Emily", "W-2:Tessellate:James",
                             "1099-INT:bank", "1098:mortgage", "1098:rental",
                             "1099-Q:529", "W-2:Brightline:Emily",
                             "1099-B:Fidelis", "1099-DIV:Fidelis",
                             "1099-DA:Keystone"},
                            {"W-2:Corwin:Emily", "W-2:Tessellate:James",
                             "1099-INT:bank", "1098:mortgage", "1098:rental",
                             "1099-Q:529", "1099-DIV:Fidelis",
                             "W-2:Brightline:Emily", "1099-DA:Keystone"}),
    }
    out = {}
    for when, (received, verified) in snapshots.items():
        r = check("CARTER-2026", exp, {k: k for k in received}, verified)
        out[when] = r
        if verbose:
            print(f"As of {when}: ready={r.ready}")
            for k, s in r.items.items():
                print(f"   {s.value:<20} {k:<26} {r.notes.get(k, '')}")
    return out


if __name__ == "__main__":
    run()
