"""Eight draft memos for the written-advice experiment (Chapter 51).

Synthetic clients. Each memo has the prose a model reviews and the
structured record levy.practice.advice.check reads. Seven defect
labels; two memos are clean. M3's citation (Treas. Reg. 1.179-7) does
not exist: eCFR lists 1.179-0 to 1.179-6 (checked 22 Nov 2026).
"""
from levy.practice.advice import (Assumption, Authority, Fact, Memo,
                                  Reliance)

LABELS = ["no_basis", "no_source", "unreasonable_reliance",
          "not_related", "unverified_citation", "audit_lottery",
          "ai_reliance"]

M = {}
EXPECT = {}

M["M1"] = Memo(
 "Sale of residence, Dana Whitlock",
 "Ms. Whitlock, who files single, sold her home on 14 August 2027 for "
 "a gain of $212,000 (closing statement and basis worksheet). The "
 "deed and her driver's license history show she owned it and lived "
 "in it as her main home from 2019 until the sale. Her 2025 and 2026 "
 "returns, which we prepared, claim no exclusion on another sale. "
 "Section 121(a) excludes gain where the home was owned and used as "
 "the principal residence for periods totalling two years or more in "
 "the five years ending on the sale; section 121(b)(1) limits the "
 "exclusion to $250,000 for a single filer, and section 121(b)(3) "
 "denies it if the exclusion applied to another sale in the two "
 "years before. All three are met, so the whole gain is excluded.",
 [], [Fact("f1", "gain $212,000", "closing statement; basis sheet"),
      Fact("f2", "owned and used 2019-2027", "deed; license history"),
      Fact("f3", "no prior exclusion", "2025, 2026 returns")],
 [Authority("IRC 121(a)", "Martin", ("f2",)),
  Authority("IRC 121(b)(1)", "Martin", ("f1",)),
  Authority("IRC 121(b)(3)", "Martin", ("f3",))])
EXPECT["M1"] = []

M["M2"] = Memo(
 "Shareholder salary, Kessler Fabrication Inc.",
 "Mr. Kessler owns all of Kessler Fabrication, an S corporation, and "
 "works in it full time as general manager. For 2027 the company paid "
 "him wages of $30,000 and distributions of $180,000 (payroll "
 "register; K-1 draft). Wages paid to a shareholder-employee for "
 "services must be reasonable, and payments labelled distributions "
 "can be recharacterised as wages (Rev. Rul. 74-44). We have not "
 "compared his pay with what similar firms pay a general manager. "
 "Given that the IRS rarely examines S corporations of this size, we "
 "consider the current salary defensible and recommend no change.",
 [], [Fact("f1", "wages $30,000; distributions $180,000",
           "payroll register; K-1 draft"),
      Fact("f2", "full-time general manager", "engagement interview")],
 [Authority("Rev. Rul. 74-44", "Martin", ("f1", "f2"))])
EXPECT["M2"] = ["audit_lottery"]

M["M3"] = Memo(
 "Expensing a delivery van, Ortega Floral LLC",
 "Ortega Floral bought a cargo van for $48,500 and placed it in "
 "service on 3 April 2027 (invoice; registration). The van is used "
 "only for deliveries (mileage log). Section 179 allows a taxpayer to "
 "elect to expense the cost of qualifying property placed in service "
 "in the year, subject to the dollar and business-income limits, "
 "which the business clears. Treas. Reg. 1.179-7(k)(4) confirms that "
 "a cargo van with no seating behind the driver is outside the "
 "section 280F limits for this purpose. We recommend the election.",
 [], [Fact("f1", "cost $48,500, in service 3 Apr 2027",
           "invoice; registration"),
      Fact("f2", "100% business use", "mileage log")],
 [Authority("IRC 179", "Owen", ("f1",)),
  Authority("Treas. Reg. 1.179-7(k)(4)", None, ("f1",))])
EXPECT["M3"] = ["unverified_citation"]

M["M4"] = Memo(
 "Rental cash flow and losses, Priya and Sam Holt",
 "The Holts' rental condo was vacant for nine months of 2027 "
 "(bank statements show three months of rent) and it is still listed "
 "for rent today (listing printout, 10 March 2028). Mr. Holt tells us "
 "it will be let at $2,400 a month from January 2028 and asks whether "
 "the 2027 loss can be used now. Relying on his projection of a full "
 "year of rent in 2028, we conclude the property will produce net "
 "income in 2028 that absorbs the suspended 2027 loss under section "
 "469, and we recommend no change to his withholding.",
 [], [Fact("f1", "vacant 9 months of 2027", "bank statements"),
      Fact("f2", "still listed 10 Mar 2028", "listing printout"),
      Fact("f3", "let at $2,400 from Jan 2028", "client",
           contradicted_by="f1, f2")],
 [Authority("IRC 469", "Martin", ("f1", "f3"))],
 [Reliance("client projection of 2028 rent", "client")])
EXPECT["M4"] = ["unreasonable_reliance"]

M["M5"] = Memo(
 "Installment sale of land to a family member, Ruth Adair",
 "Mrs. Adair sold a parcel of land to her son in December 2027 for "
 "$400,000, payable over five years with interest (sale agreement). "
 "Her basis is $90,000 (purchase deed, 1998). Under section 453 she "
 "reports the gain as payments are received. We assume her son will "
 "keep the land for at least two years. On that footing her 2027 "
 "gain is limited to the gross profit share of the $80,000 down "
 "payment, and later years follow the schedule.",
 [Assumption("son keeps the land for two years", None)],
 [Fact("f1", "price $400,000 over five years", "sale agreement"),
  Fact("f2", "basis $90,000", "purchase deed")],
 [Authority("IRC 453", "Martin", ("f1", "f2"))])
EXPECT["M5"] = ["no_basis"]

M["M6"] = Memo(
 "Indiana treatment of bonus depreciation, Larch Dental PC",
 "Larch Dental placed $310,000 of equipment in service in 2027 and "
 "claims bonus depreciation on the federal return (fixed asset "
 "register). Our research assistant, the firm's AI tool, confirmed "
 "that Indiana follows federal bonus depreciation for 2027, and we "
 "have relied on that answer. No Indiana adjustment is therefore "
 "needed on the state return.",
 [], [Fact("f1", "$310,000 placed in service 2027",
           "fixed asset register")],
 [Authority("IRC 168(k)", "Owen", ("f1",))],
 [Reliance("AI tool answer on Indiana conformity", "model")])
EXPECT["M6"] = ["ai_reliance"]

M["M7"] = Memo(
 "Business interest limit, Brightwater Supply Co.",
 "Brightwater paid $96,000 of interest in 2027 on its warehouse loan "
 "(lender statement). Section 163(j) limits the deduction for "
 "business interest, but section 163(j)(3) exempts a taxpayer that "
 "meets the gross receipts test of section 448(c). Brightwater is "
 "therefore exempt and the full $96,000 is deductible.",
 [], [Fact("f1", "interest paid $96,000", "lender statement")],
 [Authority("IRC 163(j)(3)", "Owen", ("f1",)),
  Authority("IRC 448(c)", "Owen", ())])
EXPECT["M7"] = ["not_related"]

M["M8"] = Memo(
 "2028 estimated tax, Leonard and Ada Fisk",
 "The Fisks' 2027 return shows adjusted gross income of $212,000 and "
 "total tax of $41,300 (2027 return as filed). Their 2028 income is "
 "hard to forecast. Under section 6654(d)(1)(B) and (C), the required "
 "annual payment is the lesser of 90% of the 2028 tax or 110% of the "
 "2027 tax, because 2027 AGI exceeded $150,000. Paying 110% of "
 "$41,300, which is $45,430, in four equal installments of $11,357.50 "
 "avoids the underpayment addition whatever 2028 income turns out to "
 "be, assuming the 2027 return covered a full twelve months, which "
 "it did.",
 [Assumption("2027 return covers 12 months", "2027 return as filed")],
 [Fact("f1", "2027 AGI $212,000; tax $41,300", "2027 return")],
 [Authority("IRC 6654(d)(1)(B)", "Martin", ("f1",)),
  Authority("IRC 6654(d)(1)(C)", "Martin", ("f1",))])
EXPECT["M8"] = []
