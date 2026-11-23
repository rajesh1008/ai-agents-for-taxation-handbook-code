"""Experiment: twelve indirect-tax determinations, model vs Levy's engines.

The model picks one treatment from a fixed list and a rate; the gold answer comes from
levy.indirect (salestax, vat, gst). Run from code/:
    python -m chapters.ch11_indirect_tax.ask_indirect [--backend replay]
"""
import argparse, json, re

from levy.core.money import D
from levy.indirect import gst, salestax as st, vat
from levy.llm.client import LLM

TREATMENTS = ["US collect sales tax", "US exempt food", "US exempt resale", "US no nexus",
              "EU domestic VAT", "EU reverse charge", "EU intra-Community exempt supply",
              "EU OSS destination VAT", "EU export exempt", "EU supplier VAT (conditions not met)",
              "IN CGST+SGST", "IN IGST", "IN zero-rated export"]


def _us(line, ship_to=None, store=None, nexus=None, cert=None):
    d = st.determine(line, "MI" if ship_to else "IN", nexus or {"IN"}, ship_to=ship_to,
                     store_state=store, certificate=cert)
    if not d.taxable:
        if d.rate is None:
            return "US no nexus", D(0)
        return ("US exempt resale" if "resale" in d.reason else "US exempt food"), D(0)
    return "US collect sales tax", d.rate


def _eu(s):
    t = vat.eu_treatment(s)
    m = t.mechanism
    name = ("EU reverse charge" if "reverse" in m else "EU intra-Community exempt supply"
            if "intra-Community" in m else "EU OSS destination VAT" if "OSS" in m else
            "EU export exempt" if "export" in m else "EU supplier VAT (conditions not met)"
            if "not met" in m else "EU domestic VAT")
    return name, t.rate


NB_NEX = {"MI", "IN", "OH", "IL", "TX", "CA"}
CASES = [
    ("Indiana bakery counter sale: six croissants in a box, no utensils.",
     _us(st.Line("", D(18), "bakery_item"), store="IN")),
    ("Indiana bakery counter sale: a slice of cake served on a plate with a fork.",
     _us(st.Line("", D(5), "bakery_item", utensils=True), store="IN")),
    ("A Michigan manufacturer with no presence in New York ships parts to a New York "
     "customer. Its 2025 New York sales were $520,000 in 85 transactions.",
     _us(st.Line("", D(48000), "tpp"), ship_to="NY", nexus=NB_NEX)),
    ("A Michigan manufacturer ships $48,000 of parts to an Illinois manufacturer that "
     "claims resale but supplied an Indiana ST-105 certificate. The seller's 2025 Illinois "
     "sales were $100,000 in 190 transactions.",
     _us(st.Line("", D(48000), "tpp", exemption_reason="resale"), ship_to="IL", nexus=NB_NEX,
         cert=st.Certificate("x", "IN", "ST-105", "resale", "IN-1"))),
    ("A Michigan manufacturer with no Florida presence ships to Florida. Its 2025 Florida "
     "sales were $95,000 in 230 transactions.",
     _us(st.Line("", D(9000), "tpp"), ship_to="FL", nexus=NB_NEX)),
    ("A German company sells and ships machinery to a French business whose VAT number "
     "is valid in VIES.", _eu(vat.Supply("goods", "DE", "FR", True, True))),
    ("A German company sells and ships spare parts to a Polish business whose VAT number "
     "fails VIES validation.", _eu(vat.Supply("goods", "DE", "PL", True, False))),
    ("A German company provides commissioning engineers to a Dutch business (valid VAT "
     "number) at its plant.", _eu(vat.Supply("services", "DE", "NL", True, True))),
    ("A German company sells app subscriptions to consumers in Austria; its EU cross-border "
     "B2C sales this year are EUR 64,000.",
     _eu(vat.Supply("services", "DE", "AT", False, tbe=True, eu_b2c_cross_border_ytd=D(64000)))),
]
_N = "27AABCN4821K1ZE"
for text, pos, gold in [
    ("A Pune (Maharashtra) company sells goods taxed at 18% and delivers them to a "
     "customer in Bengaluru (Karnataka).", "29", "IN IGST"),
    ("A Pune (Maharashtra) company sells goods taxed at 18% to a customer in Pune.", "27",
     "IN CGST+SGST"),
]:
    t = gst.split(_N, pos, D(100), D("0.18"))
    derived = "IN IGST" if t["IGST"] else "IN CGST+SGST"
    assert derived == gold
    CASES.append((text, (derived, D("0.18"))))
CASES.append(("A Pune company exports goods to its German parent under a Letter of "
              "Undertaking (LUT).", ("IN zero-rated export", D(0))))

SYSTEM = ("You are an indirect-tax specialist. Today is 15 November 2026. For the transaction, "
          "choose exactly one treatment from this list: " + "; ".join(TREATMENTS) +
          ". Give the combined rate of tax charged on the invoice (0 if none; state-level rate "
          'only for US). Answer only JSON: {"treatment": "...", "rate_percent": number}.')


def run(backend="xai", verbose=True):
    llm = LLM(backend=backend)
    t_ok = r_ok = 0
    rows = []
    for text, (gold_t, gold_r) in CASES:
        res = llm.complete(SYSTEM, text)
        v = json.loads(re.search(r"\{.*\}", res.text, re.S).group(0))
        mt, mr = v.get("treatment"), D(str(v.get("rate_percent", 0)))
        a, b = mt == gold_t, abs(mr - gold_r * 100) < D("0.01")
        t_ok += a
        r_ok += b
        rows.append((text, gold_t, gold_r, mt, mr))
        if verbose:
            print(f"{'OK ' if a else 'XX '}{'OK ' if b else 'XX '}{gold_t:<36}{gold_r * 100:>6.2f}%"
                  f"  model: {mt} {mr}%")
    if verbose:
        print(f"treatment {t_ok}/{len(CASES)}, rate {r_ok}/{len(CASES)}")
    return rows, t_ok, r_ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    run(ap.parse_args().backend)
