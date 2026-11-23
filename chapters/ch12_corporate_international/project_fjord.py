"""Project Fjord: would Northbridge's jurisdictions owe Pillar Two top-up tax inside a large
group? Halvorsen Group ASA (Oslo, synthetic) has consolidated revenue of about EUR 2.3 billion,
so the GloBE rules would apply to Northbridge's entities after an acquisition.

Uses the 2025 provision figures (USD) as a stand-in for GloBE income and covered taxes, which
real GloBE work adjusts (Ch12 lists the adjustments). Ends with an illustrative low-tax
jurisdiction to show the top-up arithmetic. Run from code/:
    python -m chapters.ch12_corporate_international.project_fjord
"""
from levy.core.money import D
from levy.corporate.pillar2 import in_scope, jurisdiction_topup, transitional_safe_harbour
from . import northbridge_provision as prov

HALVORSEN_REVENUE_EUR = [D(2_050_000_000), D(2_180_000_000), D(2_240_000_000),
                         D(2_310_000_000)]
NORTHBRIDGE_REVENUE_EUR = [D(64_000_000), D(67_000_000), D(70_000_000), D(74_000_000)]


def run(verbose=True):
    p = prov.run(verbose=False)
    us_income = prov.US_PRETAX - prov.BRANCH_PRETAX
    us_taxes = p["federal current"] + p["federal deferred"] + p["state current"]
    rows = {
        "United States": (us_income, us_taxes),
        "United Kingdom (Leeds PE)": (prov.BRANCH_PRETAX, p["UK current"]),
        "India": (prov.INDIA_PRETAX, p["India current"]),
        "Germany": (prov.GMBH_PRETAX, p["Germany current"]),
    }
    out = {"northbridge alone in scope": in_scope(NORTHBRIDGE_REVENUE_EUR),
           "halvorsen group in scope": in_scope(HALVORSEN_REVENUE_EUR)}
    for j, (inc, tax) in rows.items():
        out[j] = jurisdiction_topup(2025, inc, tax, D(0), D(0))
    # Illustrative jurisdiction (not Northbridge): GloBE income 10m, covered taxes 0.9m
    out["illustrative X"] = jurisdiction_topup(2026, D(10_000_000), D(900_000),
                                               payroll=D(3_000_000), tangible=D(5_000_000))
    out["illustrative X with QDMTT"] = jurisdiction_topup(
        2026, D(10_000_000), D(900_000), D(3_000_000), D(5_000_000), qdmtt=D(560_880))
    out["safe harbour India 2026"] = transitional_safe_harbour(
        2026, D(5_200_000), D(440_000), D(110_000), D(150_000))
    if verbose:
        print("Northbridge alone in scope:", out["northbridge alone in scope"])
        print("Inside Halvorsen group in scope:", out["halvorsen group in scope"])
        for j in rows:
            print(f"  {j:<28} ETR {out[j]['etr'] * 100:6.2f}%  top-up {out[j]['topup']}")
        x = out["illustrative X"]
        print(f"Illustrative X: ETR {x['etr'] * 100:.1f}%, SBIE {x['sbie']:,.0f}, "
              f"excess {x['excess']:,.0f}, top-up {x['topup']:,.0f}")
        print("With QDMTT of 560,880:", out["illustrative X with QDMTT"]["topup"])
        print("India transitional safe harbour 2026:",
              out["safe harbour India 2026"])
    return out


if __name__ == "__main__":
    run()
