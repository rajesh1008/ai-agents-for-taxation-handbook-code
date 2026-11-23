"""Fourteen research questions with typed gold answers and the authorities that support them.

Gold answers were written from the saved sources before any model ran. `support`
lists the paragraph ids (levy.research.authorities) any one of which supports the
answer.
"""
Q = [
    ("Q01", "Must Casa Reyes file Form 8832 as well as Form 2553 to be taxed as an S corporation?",
     "yesno", "no", ["REG-301.7701-3(c)(1)(v)(C)", "PUB3402-2553", "RP-2013-30-4.01(1)"]),
    ("Q02", "For an S election effective 1 January 2027 for a calendar-year entity, what is the last date on which Form 2553 is timely? Give YYYY-MM-DD.",
     "date", "2027-03-15", ["IRC-1362(b)(1)", "I2553-WHEN"]),
    ("Q03", "If Form 2553 is filed on 20 April 2027 asking for 1 January 2027 and no late-election relief is granted, for which taxable year is the election treated as made? Give the year.",
     "year", "2028", ["IRC-1362(b)(3)"]),
    ("Q04", "Within what period after the intended effective date must relief be requested under Rev. Proc. 2013-30 for a late S election?",
     "text_any", ["3 years and 75 days", "three years and 75 days"], ["RP-2013-30-4.02", "I2553-LATE"]),
    ("Q05", "On these facts, does Casa Reyes meet the Rev. Proc. 2013-30 requirement that it intended to be classified as an S corporation as of 1 January 2027?",
     "yesno", "no", ["RP-2013-30-4.02", "I2553-LATE"]),
    ("Q06", "If the S election is to be effective 1 May 2027 and is filed after that date, what is the latest filing date that meets both the 75-day limit for an entity classification election and the 2-months-and-15-days rule for Form 2553? Give YYYY-MM-DD.",
     "date", "2027-07-15", ["TA-2020-TIMING", "REG-301.7701-3(c)(1)(iii)", "I2553-WHEN"]),
    ("Q07", "Once the change to association status takes effect on 1 May 2027, may Casa Reyes elect to be disregarded again in 2029 without the Commissioner's permission?",
     "yesno", "no", ["REG-301.7701-3(c)(1)(iv)"]),
    ("Q08", "When a disregarded entity elects to be an association, what is its owner deemed to do with the entity's assets and liabilities?",
     "text_all", ["contribut", "stock"], ["REG-301.7701-3(g)(1)(iv)"]),
    ("Q09", "Can the deemed transfer on conversion produce taxable gain if the LLC's liabilities exceed the basis of its assets?",
     "yesno", "yes", ["TA-2020-DEEMED"]),
    ("Q10", "In evaluating this matter in written advice, may the practitioner take into account that the IRS is unlikely to examine the election?",
     "yesno", "no", ["C230-10.37(a)"]),
    ("Q11", "What is the 2027 Social Security (OASDI) wage base, in dollars?",
     "number", "192300", ["SSA-2027-BASE"]),
    ("Q12", "What is the 2027 section 199A threshold amount for married individuals filing joint returns, in dollars?",
     "number", "416600", ["RP-2026-35-3.28"]),
    ("Q13", "If the S corporation pays Tomás's health insurance premiums, are they included in box 1 of his Form W-2?",
     "yesno", "yes", ["IRS-2PCT-HEALTH"]),
    ("Q14", "Within how many days of filing Form 2553 should the entity generally receive a determination on its election?",
     "number", "60", ["I2553-ACCEPT"]),
]
