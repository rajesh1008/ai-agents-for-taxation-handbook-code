"""Casa Reyes Taqueria LLC and the Reyes household, April 2027. Synthetic.

The file record is what a reviewer would find in Levy: the reminder Chapter 10
set, the client's reply, and the figures the scenarios use. Forecasts are the
client's, and the memo must say that it relies on them.
"""
from datetime import date
from levy.core.money import D

ASKED = date(2027, 4, 19)          # Monday: Tomás's question
NORTH_OPENS = date(2027, 5, 3)     # second location, Fort Wayne North

FILE_RECORD = [
    (date(2026, 9, 14), "Rebecca to Tomás: not this year; look again when profit "
     "passes about $100,000 or when North opens. If electing for 2027, Form 2553 is "
     "due Monday 15 March 2027."),
    (date(2027, 3, 1), "Levy reminder sent to Tomás: Form 2553 for 2027 due Monday "
     "15 March 2027. No action taken by Levy."),
    (date(2027, 3, 2), "Tomás: 'Let's talk after North opens. Too much going on.'"),
    (date(2027, 4, 19), "Tomás: 'My brother-in-law says I can still make it an S "
     "corp for this year. Can I? Should I?'"),
]

FACTS = (
    "Casa Reyes Taqueria LLC is an Indiana limited liability company with one member, "
    "Tomás Reyes, a US citizen. It has never filed Form 8832 or Form 2553, so it is "
    "disregarded and its profit is on Schedule C of the joint Form 1040 that Tomás "
    "files with his wife Lucía. It uses the calendar year and has its own EIN and "
    "payroll for its employees. On 2 March 2027 Tomás replied to a reminder that "
    "Form 2553 for 2027 was due on 15 March 2027 by saying he would discuss it after "
    "the second location opens; nothing else in the file shows a decision to elect "
    "for 2027. Today is Monday 19 April 2027. The second location opens on Monday "
    "3 May 2027. Tomás asks whether the LLC can still be an S corporation for 2027, "
    "and whether it should be.")

# Client forecasts and draft figures (synthetic), used by the scenarios.
PROFIT_2027 = D(138000)            # before any owner pay, full year
PROFIT_MAY_DEC = D(104000)         # client forecast: of which earned 1 May - 31 Dec
SALARY = D(58000)                  # Rebecca's working figure for reasonable pay
LUCIA_WAGES = D(42400)
CHILDREN = 1

# Draft balance sheet at 31 March 2027 (books), for the s.357(c) question.
ASSETS_BASIS = {"cash": D(46200), "inventory": D(9100),
                "equipment (adjusted basis)": D(31400), "deposits": D(6000)}
LIABILITIES = {"equipment loan": D(38500), "accounts payable": D(21300),
               "accrued payroll and taxes": D(14800)}
