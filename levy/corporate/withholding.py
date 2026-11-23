"""Withholding on cross-border payments: India (2025 Act) and US chapter 3 (FDAP).

India, payments on or after 1 April 2026 (Income-tax Act, 2025): a payer of a sum chargeable
to tax to a non-resident deducts tax under section 393(2) (Table, Sl. No. 17; formerly s.195)
at the rates in force. For royalty and fees for technical services (FTS) paid to a foreign
company the Act rate is 20% (section 207; formerly s.115A), increased by surcharge (2% if the
payee's total income exceeds Rs 1 crore, 5% above Rs 10 crore) and 4% health and education
cess. Under the treaty provision (section 159; formerly s.90) the payee may use the treaty
rate where more beneficial; that rate is not grossed up for surcharge or cess, but it requires
a tax residency certificate (TRC) and Form 41 (formerly 10F; under the 2026 Rules it is
mandatory in every case, section 159(8)), and the claim must survive anti-abuse rules: the
principal purpose test (where the MLI has added one) and India's GAAR. Without a PAN,
section 397(2) can raise the rate to 20% (alternative particulars apply).
Before remitting, the payer files Form 145 (formerly 15CA), with an accountant's certificate in
Form 146 (formerly 15CB) when taxable remittances exceed Rs 5 lakh in the tax year.

US: FDAP income paid to a foreign person bears 30% withholding unless a treaty reduces it on
a valid Form W-8BEN-E that claims the treaty benefit (with limitation on benefits). Reported
on Form 1042-S, annual return Form 1042 (due 15 March).
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, Optional

from ..core.money import D, ZERO

INDIA_ACT_RATE = {"royalty": D("0.20"), "fts": D("0.20"), "interest": D("0.20"),
                  "dividend": D("0.20")}
INDIA_CESS = D("0.04")

# Treaty rates (beneficial-owner, general case). Verified against treaty texts in Ch12.
TREATY = {
    ("IN", "DE"): {"royalty": D("0.10"), "fts": D("0.10"), "interest": D("0.10"),
                   "dividend": D("0.10")},
    ("IN", "US"): {"royalty": D("0.15"), "fts": D("0.15"), "interest": D("0.15"),
                   "dividend": D("0.25")},   # 10%/15% for some royalties, 15% div if 10%+ vote
    ("US", "DE"): {"royalty": D("0"), "interest": D("0"), "dividend": D("0.15")},
}


def india_surcharge(payee_total_income: Decimal) -> Decimal:
    if payee_total_income > D(100_000_000):
        return D("0.05")
    if payee_total_income > D(10_000_000):
        return D("0.02")
    return ZERO


@dataclass
class TreatyDocs:
    trc: bool = False
    form_41: bool = False
    anti_abuse_reviewed: bool = False      # PPT where the MLI applies, GAAR otherwise: a person
    no_pe_declaration: bool = False


def india_tds(amount: Decimal, nature: str, payee_country: str,
              payee_total_income: Decimal, docs: TreatyDocs) -> Dict:
    act = INDIA_ACT_RATE[nature] * (1 + india_surcharge(payee_total_income)) * (1 + INDIA_CESS)
    treaty: Optional[Decimal] = TREATY.get(("IN", payee_country), {}).get(nature)
    missing = [k for k, ok in (("TRC", docs.trc), ("Form 41", docs.form_41),
                               ("anti-abuse review", docs.anti_abuse_reviewed),
                               ("no-PE declaration", docs.no_pe_declaration)) if not ok]
    use_treaty = treaty is not None and treaty < act and not missing
    rate = treaty if use_treaty else act
    return {"act rate": act, "treaty rate": treaty, "rate": rate,
            "basis": "treaty (s.159)" if use_treaty else "Act",
            "tds": (amount * rate).quantize(D("1")), "missing": missing}


def us_fdap(amount: Decimal, kind: str, payee_country: str, w8_valid: bool,
            lob_ok: bool) -> Dict:
    treaty = TREATY.get(("US", payee_country), {}).get(kind)
    ok = treaty is not None and w8_valid and lob_ok
    rate = treaty if ok else D("0.30")
    return {"rate": rate, "withholding": amount * rate,
            "basis": "treaty" if ok else "statutory 30%", "forms": ["1042-S", "1042"]}
