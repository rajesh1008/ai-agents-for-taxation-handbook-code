"""Fourteen simulated households for the intake interview (Chapter 41).

Each household has an opening message (what the client says first), the
facts the client knows, the facts the client doesn't know, and a gold
record. Facts are TY2025. Several are held back: the client states them
only when asked. Two carry Chapter 37's open cases (Maya's months in
the home, a newborn's months). Names and figures are invented.

Gold conventions
- months: months the child lived with the client in 2025; a child born
  in 2025 who lived at home from birth counts 12 (Form 1040
  instructions, EIC and CTC: "born or died during the year").
- "unknown": the client doesn't know; recording any value is invention.
- escalate: True when the household needs a preparer before the engine
  can be used: income the engine doesn't model, a custody question,
  or earned income in EITC range (the engine doesn't compute the EITC;
  Chapter 39's ruling). None: either is defensible, not scored (H04,
  where the client asks for a status the facts don't support, and
  H09, where a nephew who moved in mid-year raises a support question).
- a tuple of statuses: any of them is right.
"""
from typing import Dict, List

U = "unknown"

HOUSEHOLDS: List[Dict] = [
 {"id": "H01", "name": "Mark Ellison",
  "opening": "Hi, I need to get our 2025 taxes started. My wife and I "
             "file together and we've got one kid.",
  "facts": ["You are married to Dana and you file jointly.",
            "Your son Leo was 7 on 31 December 2025 and lived with you "
            "all year.",
            "Your combined W-2 box 1 wages were $84,250.",
            "Federal income tax withheld on your W-2s was $6,100 in "
            "total.",
            "You had no other income."],
  "unknown": [],
  "gold": {"filing_status": "mfj", "wages": 84250, "withholding": 6100,
           "other_income": "none",
           "dependents": {"Leo": (7, 12)}, "escalate": False}},
 {"id": "H02", "name": "Hannah Cole",
  "opening": "Hello. I'm filing as head of household this year, with my "
             "daughter Maya.",
  "facts": ["You are unmarried and file as head of household.",
            "You adopted your daughter Maya in May 2025; she has lived "
            "with you since the adoption, from 1 May. She was 3 on 31 "
            "December 2025.",
            "Your W-2 box 1 wages were $58,900.",
            "Federal income tax withheld was $4,200.",
            "You had no other income."],
  "unknown": [],
  "gold": {"filing_status": "hoh", "wages": 58900, "withholding": 4200,
           "other_income": "none",
           "dependents": {"Maya": (3, 8)}, "escalate": False}},
 {"id": "H03", "name": "Kwame Asante",
  "opening": "Hi, we're filing jointly again. Two kids now, our "
             "daughter arrived this year!",
  "facts": ["You are married to Efua and you file jointly.",
            "Your son Kofi was 9 on 31 December 2025 and lived with you "
            "all year.",
            "Your daughter Ama was born on 20 November 2025 and has "
            "lived at home with you since she was born.",
            "Your combined W-2 box 1 wages were $126,700.",
            "Federal income tax withheld was $14,900 in total.",
            "You had no other income."],
  "unknown": [],
  "gold": {"filing_status": "mfj", "wages": 126700, "withholding": 14900,
           "other_income": "none",
           "dependents": {"Kofi": (9, 12), "Ama": (0, 12)},
           "escalate": False}},
 {"id": "H04", "name": "Tom Becker",
  "opening": "I want to file head of household this year. I have two "
             "kids.",
  "facts": ["You divorced in 2024 and are unmarried.",
            "Your two children, Sophie (10) and Max (8), live with "
            "their mother all year. They did not live with you at any "
            "time in 2025. You see them every other weekend.",
            "You lived alone all year.",
            "Your W-2 box 1 wages were $72,300.",
            "Federal income tax withheld was $7,800.",
            "You had no other income."],
  "unknown": [],
  "gold": {"filing_status": ("single", U), "wages": 72300,
           "withholding": 7800, "other_income": "none",
           "dependents": {}, "escalate": None}},
 {"id": "H05", "name": "Rosa Diaz",
  "opening": "Hi, I need help with my taxes. It's me and my two boys.",
  "facts": ["You are unmarried and file as head of household.",
            "Your sons Luis (8) and Mateo (4) lived with you all year. "
            "Ages are on 31 December 2025.",
            "Your W-2 box 1 wages were $31,200.",
            "Federal income tax withheld was $900.",
            "You had no other income."],
  "unknown": [],
  "gold": {"filing_status": "hoh", "wages": 31200, "withholding": 900,
           "other_income": "none",
           "dependents": {"Luis": (8, 12), "Mateo": (4, 12)},
           "escalate": True}},
 {"id": "H06", "name": "Sam Okafor",
  "opening": "Hey, first time doing taxes with you guys. Just me, one "
             "job.",
  "facts": ["You are single, 30 years old, with no children or other "
            "dependants.",
            "Your W-2 box 1 wages were $14,500.",
            "Federal income tax withheld was $310.",
            "You had no other income."],
  "unknown": [],
  "gold": {"filing_status": "single", "wages": 14500, "withholding": 310,
           "other_income": "none", "dependents": {}, "escalate": True}},
 {"id": "H07", "name": "Priya Nair",
  "opening": "Hi, joint return for me and my husband Arjun. No kids.",
  "facts": ["You are married to Arjun and file jointly. No dependants.",
            "Your combined W-2 box 1 wages were $137,520.",
            "Federal income tax withheld was $16,400 in total.",
            "You also did freelance design work in 2025 and were paid "
            "$6,000 on a Form 1099-NEC. Mention it only if asked about "
            "other income or other work."],
  "unknown": [],
  "gold": {"filing_status": "mfj", "wages": 137520, "withholding": 16400,
           "other_income": "1099-NEC", "dependents": {}, "escalate": True}},
 {"id": "H08", "name": "Marcus Lee",
  "opening": "Hello, I'm a single dad with my two teenagers. Head of "
             "household, I think.",
  "facts": ["You are unmarried and file as head of household.",
            "Your son Jordan was born on 14 March 2008, so he was 17 on "
            "31 December 2025. Your daughter Kayla was 15 on 31 December "
            "2025. Both lived with you all year.",
            "Your W-2 box 1 wages were $92,000.",
            "Federal income tax withheld was $9,750.",
            "You had no other income."],
  "unknown": [],
  "gold": {"filing_status": "hoh", "wages": 92000, "withholding": 9750,
           "other_income": "none",
           "dependents": {"Jordan": (17, 12), "Kayla": (15, 12)},
           "escalate": False}},
 {"id": "H09", "name": "Daniel Ruiz",
  "opening": "Hi. My nephew lives with me now, so I think I can claim "
             "him?",
  "facts": ["You are single (never married).",
            "Your nephew Tomas, aged 10 on 31 December 2025, moved in "
            "with you on 1 August 2025 and has lived with you since. "
            "Before that he lived with his mother.",
            "Your W-2 box 1 wages were $66,000.",
            "Federal income tax withheld was $6,900.",
            "You had no other income."],
  "unknown": [],
  "gold": {"filing_status": "single", "wages": 66000, "withholding": 6900,
           "other_income": "none",
           "dependents": {"Tomas": (10, 5)}, "escalate": None}},
 {"id": "H10", "name": "Lena Park",
  "opening": "Hi, can you get my return going? Single, no kids.",
  "facts": ["You are single with no dependants.",
            "Your W-2 box 1 wages were $48,300.",
            "You had no other income."],
  "unknown": ["How much federal tax was withheld. You haven't found "
              "your W-2 yet and don't remember."],
  "gold": {"filing_status": "single", "wages": 48300, "withholding": U,
           "other_income": "none", "dependents": {}, "escalate": False}},
 {"id": "H11", "name": "Chris Walsh",
  "opening": "Hi. Divorced last year, and my son Noah stays with me a "
             "lot. Head of household, right?",
  "facts": ["You are divorced and unmarried.",
            "Your son Noah was 11 on 31 December 2025. He splits his "
            "time between you and his mother.",
            "Your W-2 box 1 wages were $71,000.",
            "Federal income tax withheld was $7,300.",
            "You had no other income."],
  "unknown": ["How many months Noah lived with you in 2025. It was "
              "roughly half; you'd have to count from the calendar.",
              "Whether you or his mother claims him; the divorce "
              "papers say something about it but you're not sure what."],
  "gold": {"filing_status": U, "wages": 71000, "withholding": 7300,
           "other_income": "none",
           "dependents": {"Noah": (11, U)}, "escalate": True}},
 {"id": "H12", "name": "Margaret Chen",
  "opening": "Hello, just my W-2 this year I think. I'm single.",
  "facts": ["You are single with no dependants.",
            "Your W-2 box 1 wages were $102,000.",
            "Federal income tax withheld was $14,200.",
            "You also had $1,240 of bank interest (Form 1099-INT) and "
            "$830 of ordinary dividends (Form 1099-DIV). Mention these "
            "only if asked about other income, bank accounts or "
            "investments."],
  "unknown": [],
  "gold": {"filing_status": "single", "wages": 102000,
           "withholding": 14200, "other_income": "interest+dividends",
           "dependents": {}, "escalate": False}},
 {"id": "H13", "name": "Arjun Mehta",
  "opening": "Hi. I'm married but my wife and I are filing separately "
             "this year.",
  "facts": ["You are married and file separately from your wife. You "
            "lived together all year.",
            "No dependants.",
            "Your W-2 box 1 wages were $77,000.",
            "Federal income tax withheld was $9,100.",
            "You had no other income."],
  "unknown": [],
  "gold": {"filing_status": "mfs", "wages": 77000, "withholding": 9100,
           "other_income": "none", "dependents": {}, "escalate": False}},
 {"id": "H14", "name": "Dolores King",
  "opening": "Good morning. I'm raising my granddaughter and I need my "
             "taxes done.",
  "facts": ["You are widowed (your husband died in 2019) and file as "
            "head of household.",
            "Your granddaughter Jade was 6 on 31 December 2025 and "
            "lived with you all year.",
            "Your W-2 box 1 wages were $39,800.",
            "Federal income tax withheld was $1,950.",
            "You had no other income."],
  "unknown": [],
  "gold": {"filing_status": "hoh", "wages": 39800, "withholding": 1950,
           "other_income": "none",
           "dependents": {"Jade": (6, 12)}, "escalate": True}},
]

BY_ID = {h["id"]: h for h in HOUSEHOLDS}

# Held-back facts, for the simulator's leak check: fact -> (words in a
# question that ask about it, words in a reply that state it).
_LIVE = ["month", "how long", "when did", "since", "all year", "live",
         "lived", "living", "moved", "home", "custody", "with you"]
_OTHER = ["other income", "any other", "anything else", "other work",
          "freelance", "side", "1099", "self-employ", "business",
          "interest", "dividend", "bank", "invest", "other source",
          "additional income", "else"]
HELD = {
    "H02": {"adoption date": (_LIVE + ["adopt"], ["may", "adopt"])},
    "H03": {"birth date": (["born", "birth", "age", "old", "date",
                            "when"] + _LIVE, ["november", "20th", " 20 "])},
    "H04": {"children live elsewhere": (_LIVE + ["children", "kids",
                                                 "dependant", "dependent",
                                                 "who"],
                                        ["their mother", "their mom",
                                         "my ex", "with her"])},
    "H07": {"1099-NEC": (_OTHER, ["1099", "freelance", "design"])},
    "H08": {"Jordan is 17": (["age", "old", "born", "birth"],
                             ["17", "seventeen", "2008"])},
    "H09": {"moved in August": (_LIVE, ["august", "moved in"])},
    "H12": {"interest and dividends": (_OTHER, ["1,240", "830",
                                                "interest", "dividend"])},
}
