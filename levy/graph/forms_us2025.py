"""Form-to-form flows for tax year 2025, as data, each with its source.

Every row was read from the 2025 form or its instructions (checked
16 Nov 2026): the Shareholder's Instructions for Schedule K-1 (Form
1120-S), Form 1040 and Schedules 1, 2, 3, A, D, E and SE, and Forms 2441,
4562, 7203, 8959 and 8995. Line ids are "<form>:<line>". GOVERNED_BY and
LIMITED_BY name the provisions a reviewer would expect an answer about
that line to cite; they are the firm's judgement, reviewed like code.
"""

I = "Shareholder's Instructions for Sch. K-1 (Form 1120-S) (2025)"

FORMS = {
    "1120-S:2025": "Form 1120-S, U.S. Income Tax Return for an S Corporation",
    "K-1(1120-S):2025": "Schedule K-1 (Form 1120-S), Shareholder's Share",
    "1040:2025": "Form 1040, U.S. Individual Income Tax Return",
    "Sch1:2025": "Schedule 1 (Form 1040), Additional Income and Adjustments",
    "Sch2:2025": "Schedule 2 (Form 1040), Additional Taxes",
    "Sch3:2025": "Schedule 3 (Form 1040), Additional Credits and Payments",
    "SchA:2025": "Schedule A (Form 1040), Itemized Deductions",
    "SchC:2025": "Schedule C (Form 1040), Profit or Loss From Business",
    "SchD:2025": "Schedule D (Form 1040), Capital Gains and Losses",
    "SchE:2025": "Schedule E (Form 1040), Supplemental Income and Loss",
    "SchSE:2025": "Schedule SE (Form 1040), Self-Employment Tax",
    "8949:2025": "Form 8949, Sales and Other Dispositions of Capital Assets",
    "W-2:2025": "Form W-2, Wage and Tax Statement",
    "2441:2025": "Form 2441, Child and Dependent Care Expenses",
    "4562:2025": "Form 4562, Depreciation and Amortization",
    "7203:2025": "Form 7203, S Corporation Shareholder Stock and Debt Basis",
    "8959:2025": "Form 8959, Additional Medicare Tax",
    "8995:2025": "Form 8995, Qualified Business Income Deduction",
}

# (from line, to line, source)
FLOWS = [
    ("1120-S:K1", "K-1(1120-S):1", "Form 1120-S Sch. K and K-1 items correspond"),
    ("1120-S:K4", "K-1(1120-S):4", "Form 1120-S Sch. K and K-1 items correspond"),
    ("1120-S:K11", "K-1(1120-S):11", "Form 1120-S Sch. K and K-1 items correspond"),
    ("1120-S:K12a", "K-1(1120-S):12A", "Form 1120-S Sch. K and K-1 items correspond"),
    ("1120-S:K16d", "K-1(1120-S):16D", "Form 1120-S Sch. K and K-1 items correspond"),
    ("1120-S:K17", "K-1(1120-S):17V", "Form 1120-S Sch. K and K-1 items correspond"),
    ("K-1(1120-S):1", "SchE:28", I + ", Box 1: column (i) or (k) if material participation"),
    ("K-1(1120-S):4", "1040:2b", I + ", Box 4"),
    ("K-1(1120-S):11", "4562:12", I + ", Box 11: complete Part I of Form 4562"),
    ("4562:12", "SchE:28", I + ", Box 11: column (j) if not passive, after basis and at-risk limits"),
    ("K-1(1120-S):12A", "SchA:11", I + ", Box 12 code A: subject to the 60% AGI limit"),
    ("K-1(1120-S):16D", "7203:6", I + ", Box 16 code D; Form 7203 line 6"),
    ("K-1(1120-S):17V", "8995:15", I + ", Box 17 code V: Form 8995 or 8995-A"),
    ("SchE:28", "SchE:32", "Schedule E (2025) line 32"),
    ("SchE:32", "SchE:41", "Schedule E (2025) line 41"),
    ("SchE:41", "Sch1:5", "Schedule E (2025) line 41; Schedule 1 line 5"),
    ("SchC:31", "Sch1:3", "Schedule 1 (2025) line 3"),
    ("SchC:31", "SchSE:2", "Schedule SE (2025) line 2"),
    ("SchSE:2", "SchSE:12", "Schedule SE (2025) lines 2-12"),
    ("SchSE:12", "Sch2:4", "Schedule SE (2025) line 12"),
    ("SchSE:12", "SchSE:13", "Schedule SE (2025) line 13"),
    ("SchSE:13", "Sch1:15", "Schedule SE (2025) line 13; Schedule 1 line 15"),
    ("Sch1:3", "Sch1:10", "Schedule 1 (2025) line 10"),
    ("Sch1:5", "Sch1:10", "Schedule 1 (2025) line 10"),
    ("Sch1:10", "1040:8", "Schedule 1 (2025) line 10; Form 1040 line 8"),
    ("Sch1:15", "Sch1:26", "Schedule 1 (2025) line 26"),
    ("Sch1:26", "1040:10", "Form 1040 (2025) line 10"),
    ("1040:2b", "1040:9", "Form 1040 (2025) line 9"),
    ("1040:7a", "1040:9", "Form 1040 (2025) line 9"),
    ("1040:8", "1040:9", "Form 1040 (2025) line 9"),
    ("1040:9", "1040:11a", "Form 1040 (2025) line 11a"),
    ("1040:10", "1040:11a", "Form 1040 (2025) line 11a"),
    ("SchA:11", "SchA:17", "Schedule A (2025) line 17"),
    ("SchA:17", "1040:12e", "Schedule A (2025) line 17; Form 1040 line 12e"),
    ("8995:15", "1040:13a", "Form 8995 (2025) line 15; Form 1040 line 13a"),
    ("8949:totals", "SchD:16", "Schedule D (2025) lines 1b-16"),
    ("SchD:16", "SchD:21", "Schedule D (2025) line 21 if a loss"),
    ("SchD:16", "1040:7a", "Schedule D (2025) line 16 if a gain"),
    ("SchD:21", "1040:7a", "Schedule D (2025) line 21: smaller of loss or $3,000"),
    ("W-2:5", "8959:1", "Form 8959 (2025) line 1"),
    ("8959:1", "8959:18", "Form 8959 (2025) lines 1-18"),
    ("8959:18", "Sch2:11", "Form 8959 (2025) line 18"),
    ("W-2:6", "8959:24", "Form 8959 (2025) Part V"),
    ("8959:24", "1040:25c", "Form 8959 (2025) line 24; Form 1040 line 25c"),
    ("W-2:10", "2441:31", "Form 2441 (2025) Part III, dependent care benefits"),
    ("2441:31", "2441:3", "Form 2441 (2025) line 3: from Part III line 31"),
    ("2441:3", "2441:11", "Form 2441 (2025) lines 3-11"),
    ("2441:11", "Sch3:2", "Form 2441 (2025) line 11; Schedule 3 line 2"),
]

GOVERNED_BY = {
    "1120-S:K11": ["us/irc/179/a"],
    "K-1(1120-S):1": ["us/irc/1366/a/1"],
    "K-1(1120-S):11": ["us/irc/1366/a/1/A"],
    "K-1(1120-S):12A": ["us/irc/1366/a/1/A", "us/irc/170/a"],
    "K-1(1120-S):16D": ["us/irc/1368/b"],
    "K-1(1120-S):17V": ["us/irc/199A/a"],
    "4562:12": ["us/irc/179/a"],
    "7203:6": ["us/irc/1367/a/2/A"],
    "SchA:11": ["us/irc/170/a"],
    "8995:15": ["us/irc/199A/a"],
    "SchSE:12": ["us/irc/1401/a"],
    "SchSE:2": ["us/irc/1402/a"],
    "SchSE:13": ["us/irc/164/f"],
    "SchD:21": ["us/irc/1211/b"],
    "8949:totals": ["us/irc/1001/a"],
    "8959:18": ["us/irc/3101/b/2"],
    "8959:24": ["us/irc/3102/f"],
    "2441:11": ["us/irc/21/a"],
    "2441:31": ["us/irc/129/a"],
}

LIMITED_BY = {
    "4562:12": ["us/irc/179/b/1", "us/irc/179/b/3/A", "us/irc/179/d/8"],
    "SchE:28": ["us/irc/1366/d/1", "us/irc/469/a"],
    "SchA:11": ["us/irc/170/b/1/G"],
    "SchD:21": ["us/irc/1212/b"],
    "2441:3": ["us/irc/21/c"],
    "8949:totals": ["us/irc/1091/a"],
}
