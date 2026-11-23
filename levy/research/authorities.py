"""A small authority corpus for one research question, cut into cited paragraphs.

Each paragraph is cut from a saved primary or secondary source by two anchors
(the text from the first anchor through the end of the second), so its text is
exactly the source's text and a changed source fails loudly. Each carries a kind
and a rank, used only to order authorities in a memo: statute 1, regulation 2,
revenue procedure 3, agency guidance such as IRS instructions, publications and
web pages and SSA figures 4 (not precedential authority, but the agency's stated
position), secondary 6.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple
import re

SRC = (Path(__file__).resolve().parents[2] / "chapters" / "ch29_research_planning"
       / "sources")
RANK = {"statute": 1, "regulation": 2, "revproc": 3, "guidance": 4,
        "secondary": 6}


@dataclass(frozen=True)
class Authority:
    pid: str          # paragraph id used in citations, e.g. "IRC-1362(b)(3)"
    cite: str         # how a memo writes it
    kind: str
    text: str

    @property
    def rank(self) -> int:
        return RANK[self.kind]


# pid, cite, kind, file, first anchor, last anchor
SPEC: List[Tuple[str, str, str, str, str, str]] = [
    ("IRC-1362(a)", "IRC § 1362(a)", "statute", "us_irc_1362.txt",
     "(1) In general Except as provided in subsection (g)",
     "consent to such election."),
    ("IRC-1362(b)(1)", "IRC § 1362(b)(1)", "statute", "us_irc_1362.txt",
     "(1) In general An election under subsection (a)",
     "on or before the 15th day of the 3d month of the taxable year."),
    ("IRC-1362(b)(3)", "IRC § 1362(b)(3)", "statute", "us_irc_1362.txt",
     "(3) Election made after 1st 2½ months",
     "then such election shall be treated as made for the following taxable year."),
    ("IRC-1362(b)(5)", "IRC § 1362(b)(5)", "statute", "us_irc_1362.txt",
     "(5) Authority to treat late elections", "(and paragraph (3) shall not apply)."),
    ("IRC-1362(c)", "IRC § 1362(c)", "statute", "us_irc_1362.txt",
     "(c) Years for which effective", "until such election is terminated under subsection (d)."),
    ("REG-301.7701-3(c)(1)(iii)", "Treas. Reg. § 301.7701-3(c)(1)(iii)", "regulation",
     "us_reg_301_7701_3.txt", "( iii ) Effective date of election.",
     "will be effective as of January 1, 1997."),
    ("REG-301.7701-3(c)(1)(iv)", "Treas. Reg. § 301.7701-3(c)(1)(iv)", "regulation",
     "us_reg_301_7701_3.txt", "( iv ) Limitation. If an eligible entity makes",
     "is not considered a change for purposes of this paragraph (c)(1)(iv) ."),
    ("REG-301.7701-3(c)(1)(v)(C)", "Treas. Reg. § 301.7701-3(c)(1)(v)(C)", "regulation",
     "us_reg_301_7701_3.txt", "( C ) S corporations. An eligible entity",
     "to be classified as other than an association."),
    ("REG-301.7701-3(g)(1)(iv)", "Treas. Reg. § 301.7701-3(g)(1)(iv)", "regulation",
     "us_reg_301_7701_3.txt", "( iv ) Disregarded entity to an association.",
     "in exchange for stock of the association."),
    ("REG-301.7701-3(g)(3)(i)", "Treas. Reg. § 301.7701-3(g)(3)(i)", "regulation",
     "us_reg_301_7701_3.txt", "( i ) In general. An election under paragraph (c)(1)(i) of this section that changes",
     "the first day of the partnership's taxable year will be January 1."),
    ("RP-2013-30-4.01(1)", "Rev. Proc. 2013-30, § 4.01(1)", "revproc",
     "us_revproc_2013_30.txt", "(1) Deemed Entity Classification Election. For purposes",
     "requirements to qualify as a small business corporation under § 1361(b)."),
    ("RP-2013-30-4.02", "Rev. Proc. 2013-30, § 4.02", "revproc", "us_revproc_2013_30.txt",
     ".02 General Requirements for Relief.", "to correct the mistake upon its discovery."),
    ("RP-2013-30-4.03(1)", "Rev. Proc. 2013-30, § 4.03(1)", "revproc",
     "us_revproc_2013_30.txt", "(1) In general. The Requesting Entity may request relief",
     "\"FILED PURSUANT TO REV. PROC. 2013-30.\""),
    ("I2553-WHEN", "Instructions for Form 2553 (Rev. Dec. 2020), When To Make the Election",
     "guidance", "us_i2553_2020.txt", "When To Make the Election Complete and file",
     "use the close of the last day of the calendar month."),
    ("I2553-EX1", "Instructions for Form 2553 (Rev. Dec. 2020), Example 1", "guidance",
     "us_i2553_2020.txt", "A calendar year small business corporation begins its first tax year on January 7.",
     "an election made before January 7 won’t be valid."),
    ("I2553-LATE", "Instructions for Form 2553 (Rev. Dec. 2020), Relief for a Late S Corporation Election Filed by a Corporation",
     "guidance", "us_i2553_2020.txt", "A late election to be an S corporation generally is effective",
     "Form 2553 will be filed within 3 years and 75 days of the date entered on line E of Form 2553;"),
    ("I2553-ITEM-E", "Instructions for Form 2553 (Rev. Dec. 2020), Item E", "guidance",
     "us_i2553_2020.txt", ". Form 2553 generally must be filed no later than 2 months and 15 days after the date entered for item E.",
     "should enter the beginning date of the first tax year for which it wants the election to be effective."),
    ("I2553-ACCEPT", "Instructions for Form 2553 (Rev. Dec. 2020), Acceptance or Nonacceptance of Election",
     "guidance", "us_i2553_2020.txt", "The service center will notify the corporation (entity)",
     "take follow-up action by calling 1-800-829-4933"),
    ("PUB3402-2553", "IRS Pub. 3402 (03/2020), LLCs Classified as Corporations", "guidance",
     "us_pub3402_extract.txt", "An LLC with either a single member",
     "in addition to the S corporation classification."),
    ("IRS-REASCOMP", "IRS, S Corporation Compensation and Medical Insurance Issues",
     "guidance", "us_irs_s_corp_compensation.txt",
     "S corporations must pay reasonable compensation",
     "The use of a formula to determine compensation"),
    ("IRS-2PCT-HEALTH", "IRS, S Corporation Compensation and Medical Insurance Issues (2-percent shareholder premiums)",
     "guidance", "us_irs_s_corp_compensation.txt",
     "Health and accident insurance premiums paid on behalf of a greater than 2-percent",
     "but is not included in Boxes 3 and 5 of Form W-2."),
    ("C230-10.37(a)", "31 C.F.R. § 10.37(a) (Circular 230)", "regulation", "us_c230_10_37.txt",
     "( 2 ) The practitioner must—",
     "are incorrect, incomplete, or inconsistent."),
    ("RP-2026-35-3.28", "Rev. Proc. 2026-35, § 3.28", "revproc", "us_revproc_2026_35.txt",
     "(1) Threshold Amounts. For taxable years beginning in 2027",
     "active qualified business income is $415."),
    ("RP-2026-35-3.05", "Rev. Proc. 2026-35, § 3.05(1)", "revproc", "us_revproc_2026_35.txt",
     "(1) Maximum amount of the credit. For taxable years beginning in 2027",
     "under § 24(a) is $2,300."),
    ("SSA-2027-BASE", "SSA, Contribution and Benefit Base (2027)",
     "guidance", "us_ssa_wage_base_2027.txt", "For earnings in 2027, this base is $192,300.",
     "for self-employment income in 2027 is 12.4 percent."),
    ("TA-2020-DEEMED", "Markwood, The Tax Adviser (Apr. 2020), deemed transfer", "secondary",
     "ta_2020_apr_llc_s_election.txt", "If the election is made, the entity is deemed to transfer",
     "the LLC’s liabilities do not exceed the basis of its assets (Sec. 357(c))."),
    ("TA-2020-TIMING", "Markwood, The Tax Adviser (Apr. 2020), filing window", "secondary",
     "ta_2020_apr_llc_s_election.txt", "The authors recommend that the Form 2553 be filed",
     "within both the Form 8832 and Form 2553 filing limits."),
    ("TA-2020-MIDYEAR", "Markwood, The Tax Adviser (Apr. 2020), planning tip", "secondary",
     "ta_2020_apr_llc_s_election.txt", "Planning tip : An LLC that is making the election",
     "has members, acquires assets, or begins conducting business."),
]


def _ws(s: str) -> str:
    return re.sub(r"\s+", " ", s)


def _cut(text: str, first: str, last: str) -> str:
    text, first, last = _ws(text), _ws(first), _ws(last)
    i = text.find(first)
    if i < 0:
        raise KeyError(f"anchor not found: {first[:50]!r}")
    j = text.find(last, i)
    if j < 0:
        raise KeyError(f"end anchor not found: {last[:50]!r}")
    return text[i:j + len(last)].strip()


def load() -> Dict[str, Authority]:
    out = {}
    cache: Dict[str, str] = {}
    for pid, cite, kind, fn, a, b in SPEC:
        if fn not in cache:
            cache[fn] = (SRC / fn).read_text()
        out[pid] = Authority(pid, cite, kind, _cut(cache[fn], a, b))
    return out


def norm(s: str) -> str:
    """Whitespace and quote-mark normalisation for verbatim checks."""
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("—", "-").replace("–", "-")
    return re.sub(r"\s+", " ", s).strip().lower()
