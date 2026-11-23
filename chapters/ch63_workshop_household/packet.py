"""The Carters' TY2026 document packet as plain text (synthetic).

Built from Chapter 25's household so that every figure a model sees is
the figure Levy's engine used. Eighteen documents, as in Chapter 60's
lineage graph; the trade history and the depreciation schedule come
from Ashgrove's own files.
"""
from chapters.ch25_preparer.carters2026 import household


def _m(x):
    return f"{x:,.2f}"


def documents():
    h = household()
    docs = []
    for w in h.w2s:
        who = "James Carter" if w.owner == "primary" else "Emily Carter"
        extra = "".join(f"; box 14 {k} {_m(v)}" for k, v in w.box14.items())
        docs.append((f"W-2 {w.employer}",
                     f"Form W-2 2026, employee {who}, employer {w.employer}. "
                     f"Box 1 wages {_m(w.wages)}; box 2 federal income tax "
                     f"withheld {_m(w.fed_withholding)}; box 5 Medicare wages "
                     f"{_m(w.medicare_wages)}; box 6 Medicare tax withheld "
                     f"{_m(w.medicare_withheld)}; box 17 Indiana income tax "
                     f"{_m(w.state_withholding)}; box 19 local income tax "
                     f"{_m(w.local_withholding)}{extra}."))
    rows = []
    for s in h.sales:
        if s.form == "1099-DA":
            continue
        rows.append(f"{s.description}: acquired {s.acquired}, sold {s.sold}, "
                    f"proceeds {_m(s.proceeds)}, cost basis "
                    f"{_m(s.reported_basis)}, short-term, basis reported to IRS")
    docs.append(("1099-B Fidelis", "Form 1099-B 2026, Fidelis Brokerage, "
                 "James Carter. " + "; ".join(rows) + "."))
    for v in h.vests:
        docs.append((f"Vest statement {v.grant}",
                     f"Tessellate Software RSU release confirmation, grant "
                     f"{v.grant}, vest date {v.vest_date}: {v.shares} shares "
                     f"released at fair market value {_m(v.fmv_per_share)} "
                     f"per share; value taxed as wages "
                     f"{_m(v.shares * v.fmv_per_share)}. Shares withheld for "
                     f"taxes were sold the same day (sell-to-cover)."))
    btc = [s for s in h.sales if s.form == "1099-DA"][0]
    docs.append(("1099-DA Keystone",
                 f"Form 1099-DA 2026, Keystone Exchange, James Carter. "
                 f"0.04 BTC, date acquired: various, sold {btc.sold}, gross "
                 f"proceeds {_m(btc.proceeds)}, cost basis not reported "
                 f"(noncovered)."))
    docs.append(("Keystone trade history",
                 "Keystone Exchange trade history CSV (extract): "
                 "2024-02-10 buy 0.16 BTC, total cost 8,280.00; "
                 "2025-03-14 sell 0.12 BTC; 2026-06-20 sell 0.04 BTC. "
                 "No other BTC purchases."))
    docs.append(("1099-INT", f"Form 1099-INT 2026, Bank of Fishers, box 1 "
                 f"interest {_m(h.interest)}."))
    docs.append(("1099-DIV Fidelis", f"Form 1099-DIV 2026, Fidelis Brokerage, "
                 f"box 1a ordinary dividends {_m(h.ordinary_dividends)}, box "
                 f"1b qualified dividends {_m(h.qualified_dividends)}."))
    it = h.itemized
    docs.append(("1098 main home", f"Form 1098 2026, main home in Carmel, "
                 f"mortgage interest {_m(it.mortgage_interest)}."))
    docs.append(("Property tax main home", f"Hamilton County property tax "
                 f"paid in 2026 on main home {_m(it.real_estate_tax)}."))
    r = h.rentals[0]
    ex = "; ".join(f"{k} {_m(v)}" for k, v in r.expenses.items())
    docs.append(("Rental ledger", f"Rental ledger 2026, {r.address}: rents "
                 f"received {_m(r.rents)}; {ex}. Owners actively manage "
                 f"the property."))
    docs.append(("Depreciation schedule", f"Ashgrove depreciation schedule: "
                 f"duplex building basis (excluding land) {_m(r.building_basis)}, "
                 f"placed in service {r.placed_in_service}, residential "
                 f"rental 27.5 years straight line, mid-month. Furnace "
                 f"replaced {r.improvements[0][1]} cost "
                 f"{_m(r.improvements[0][0])}, capital improvement."))
    docs.append(("2025 Schedule E carryforward", f"2025 return (Ashgrove): "
                 f"rental passive loss suspended and carried to 2026 "
                 f"{_m(r.prior_suspended_loss)}. 2025 Form 1040 total tax "
                 f"46,207; 2025 AGI 312,719."))
    docs.append(("DAF receipt", "Fidelis Charitable donor-advised fund "
                 "contribution receipt, 18 December 2026, cash 12,000.00; no "
                 "goods or services provided."))
    docs.append(("Church giving statement", "Cash gifts to church in 2026: "
                 "1,450.00 (written acknowledgment attached)."))
    docs.append(("Childcare statement", f"After-school care 2026 for Leo "
                 f"(age 10): {_m(h.care_expenses)} paid; provider EIN "
                 f"on file."))
    docs.append(("1099-Q", f"Form 1099-Q 2026, Indiana529 Direct, "
                 f"beneficiary Noah, gross distribution "
                 f"{_m(h.qualified_529_distribution)}; qualified tuition and "
                 f"room paid in 2026 {_m(h.qualified_529_expenses)}."))
    kids = ", ".join(f"{d.first_name} age {d.age_at_year_end} at 31 Dec 2026"
                     for d in h.dependents)
    docs.append(("Household facts", f"James (45) and Emily (44) Carter, "
                 f"married filing jointly, Carmel, Hamilton County, Indiana. "
                 f"Children living with them all year: {kids}. Noah is a "
                 f"full-time student. No estimated tax payments for 2026."))
    return docs


def packet_text():
    return "\n\n".join(f"[{i + 1}] {t}\n{b}"
                       for i, (t, b) in enumerate(documents()))


if __name__ == "__main__":
    d = documents()
    print(len(d), "documents,", len(packet_text().split()), "words")
    print(packet_text())
