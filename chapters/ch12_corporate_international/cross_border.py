"""Two cross-border payments in the week of 2 November 2026, and the withholding on each.

Synthetic data. Run from code/:  python -m chapters.ch12_corporate_international.cross_border
1. Northbridge India pays Northbridge GmbH Rs 2.4 crore for commissioning-engineering
   support (FTS): India, Income-tax Act 2025, section 393(2), India-Germany treaty.
2. Northbridge Inc pays Northbridge GmbH a USD 300,000 royalty for a gearbox design:
   US chapter 3 withholding, US-Germany treaty (Article 12).
"""
from levy.core.money import D
from levy.corporate.withholding import TreatyDocs, india_tds, us_fdap

FTS = D(24_000_000)                 # Rs 2,40,00,000
GMBH_INDIA_INCOME = D(24_000_000)   # above Rs 1 crore: 2% surcharge on the Act rate


def run(verbose=True):
    cases = {
        "documents complete": TreatyDocs(trc=True, form_41=True, anti_abuse_reviewed=True,
                                         no_pe_declaration=True),
        "Form 41 not yet filed": TreatyDocs(trc=True, form_41=False, anti_abuse_reviewed=True,
                                            no_pe_declaration=True),
    }
    out = {}
    for name, docs in cases.items():
        r = india_tds(FTS, "fts", "DE", GMBH_INDIA_INCOME, docs)
        out[name] = r
        if verbose:
            print(f"India FTS, {name}: rate {r['rate'] * 100:.3f}% ({r['basis']}), "
                  f"TDS Rs {r['tds']:,}  missing: {', '.join(r['missing']) or 'none'}")
    for valid in (True, False):
        r = us_fdap(D(300_000), "royalty", "DE", w8_valid=valid, lob_ok=True)
        out[f"US royalty, W-8BEN-E valid={valid}"] = r
        if verbose:
            print(f"US royalty, W-8BEN-E valid={valid}: {r['rate'] * 100:.0f}% "
                  f"({r['basis']}), withhold ${r['withholding']:,.0f}")
    return out


if __name__ == "__main__":
    run()
