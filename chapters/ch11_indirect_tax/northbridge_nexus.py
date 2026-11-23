"""Northbridge Components: where must it collect sales tax, and are its certificates good?

Synthetic 2025 sales by destination state. Run from code/:
    python -m chapters.ch11_indirect_tax.northbridge_nexus
"""
from datetime import date

from levy.core.money import D
from levy.indirect.salestax import Certificate, Line, determine, has_nexus
from levy.rules.ty2025 import OutOfScope

SALES_2025 = {   # state: (sales $, transactions, physical presence)
    "MI": (D(9800000), 2140, True),      # Grand Rapids plant and warehouse
    "IN": (D(1420000), 310, False),
    "OH": (D(2600000), 520, False),
    "IL": (D(100000), 190, False),
    "CA": (D(610000), 75, False),
    "TX": (D(1100000), 140, False),
    "NY": (D(520000), 85, False),
    "FL": (D(95000), 230, False),
    "WI": (D(300000), 70, False),
    "PA": (D(640000), 120, False),
}

CERTS = {
    "Ohio distributor": Certificate("Buckeye Bearing Supply", "OH", "STEC B", "resale", "OH-77120"),
    "Illinois OEM": Certificate("Prairie Motion Inc", "IN", "ST-105", "resale", "IN-0049912"),
    "Michigan OEM": Certificate("Lakeshore Drives LLC", "MI", "Form 3372", "resale", "MI-55120",
                                signed=False),
    "California distributor": Certificate("Pacific Power Transmission", "CA", "MTC Uniform",
                                          "resale", "CA-SR-102233"),
    "Indiana distributor": Certificate("Hoosier Industrial", "IN", "ST-105", "resale",
                                       "IN-0031207"),
}
SHIP_TO = {"Ohio distributor": "OH", "Illinois OEM": "IL", "Michigan OEM": "MI",
           "California distributor": "CA", "Indiana distributor": "IN"}


def nexus_scan(verbose=True):
    nexus, refused = set(), []
    for st, (sales, n, phys) in SALES_2025.items():
        try:
            yes = has_nexus(st, sales, n, phys)
            if yes:
                nexus.add(st)
            if verbose:
                why = "physical presence" if phys else f"${sales:,} / {n} transactions"
                print(f"  {st}: {'NEXUS   ' if yes else 'no nexus'}  {why}")
        except OutOfScope as e:
            refused.append(st)
            if verbose:
                print(f"  {st}: REFUSED   {e}")
    return nexus, refused


def certificates(nexus, verbose=True):
    out = {}
    for buyer, cert in CERTS.items():
        line = Line("bearing assemblies", D("48000.00"), "tpp", exemption_reason="resale")
        d = determine(line, "MI", nexus, ship_to=SHIP_TO[buyer], certificate=cert,
                      on=date(2026, 10, 15))
        out[buyer] = d
        if verbose:
            tax = f"tax {d.tax:,}" if d.taxable else "no tax"
            local = " + local rate" if d.local_rate_required else ""
            print(f"  {buyer:<24}{d.state}  {tax}{local}  {d.reason}")
    return out


if __name__ == "__main__":
    print("Economic nexus, 2025 sales:")
    nx, _ = nexus_scan()
    print("\nResale certificates on a $48,000 shipment:")
    certificates(nx)
