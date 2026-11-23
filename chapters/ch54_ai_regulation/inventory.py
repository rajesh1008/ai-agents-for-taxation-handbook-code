"""Ashgrove's AI inventory as of April 2028 (Chapter 54).

Twelve systems, each described twice: once for the EU AI Act
(levy.regulation.aiact.System) and once for US state AI laws
(levy.regulation.statelaw.Use). The facts are the firm's own reading
of each system, written by Rebecca Lang and Simon Archer; people
counts are the firm's 2028 season figures. "output_in_eu" is True
where output is used for one of the 38 EU-resident clients or for
Northbridge GmbH's employees.
"""
from datetime import date

from levy.regulation.aiact import System
from levy.regulation.statelaw import Use

SYSTEMS = [
    System("S01", "Intake organiser", "extract fields from client "
           "documents into the return workpapers", role="both",
           output_in_eu=True),
    System("S02", "Levy preparer", "draft returns, workpaper memos "
           "and client letters for staff review", role="both",
           output_in_eu=True, generates=True),
    System("S03", "Client desk (chat)", "answer client questions "
           "about status, documents and deadlines", role="both",
           output_in_eu=True, interacts=True, generates=True),
    System("S04", "Voice line", "take calls in season and route "
           "them", role="both", output_in_eu=True, interacts=True,
           generates=True),
    System("S05", "Return risk score", "flag returns with fraud or "
           "identity-theft signals for a person to check",
           role="both", output_in_eu=True),
    System("S06", "Seasonal hiring screener", "rank applicants for "
           "seasonal preparer roles (vendor product)",
           role="deployer", output_in_eu=False, annex_iii="4(a)",
           profiling=True, decides_on_people=True),
    System("S07", "Review allocator", "assign returns to reviewers "
           "using each reviewer's past error rates", role="both",
           output_in_eu=False, annex_iii="4(b)", profiling=True,
           at_workplace=True, decides_on_people=True),
    System("S08", "Staff quality dashboard", "score preparers' "
           "review findings; read at bonus time", role="both",
           output_in_eu=False, annex_iii="4(b)", profiling=True,
           at_workplace=True, decides_on_people=True),
    System("S09", "Fee quote model", "suggest a fee from the "
           "client's forms and history", role="both",
           output_in_eu=True),
    System("S10", "Newsletter drafter", "draft the monthly client "
           "newsletter for a partner to edit", role="both",
           output_in_eu=True, generates=True,
           publishes_public_interest=True, editorial_review=True),
    System("S11", "Identity check", "match a selfie to a photo ID "
           "at onboarding (vendor product, one-to-one)",
           role="deployer", output_in_eu=True),
    System("S12", "Secondee interview scheduler", "propose "
           "interview slots for Northbridge GmbH secondment "
           "candidates", role="both", output_in_eu=True,
           annex_iii="4(a)", derogation="a"),
]

USES = {
    "S01": Use("S01", True, "tax", False, co_people=118),
    "S02": Use("S02", True, "tax", False, co_people=118),
    "S03": Use("S03", True, "tax", False, co_people=118, ut_people=6,
               generative_high_risk=True, nl_only_aup=True),
    "S04": Use("S04", True, "tax", False, co_people=118, ut_people=6,
               generative_high_risk=True, nl_only_aup=True),
    "S05": Use("S05", True, "tax", True, co_people=118),
    "S06": Use("S06", True, "employment", True, co_people=37),
    "S07": Use("S07", True, "employment", False, co_people=3),
    "S08": Use("S08", True, "employment", True, co_people=3),
    "S09": Use("S09", True, "tax", True, co_people=118),
    "S10": Use("S10", False, None, False),
    "S11": Use("S11", True, "tax", True, co_people=118),
    "S12": Use("S12", True, "employment", False),
}

DAYS = [date(2026, 8, 2), date(2026, 12, 2), date(2027, 1, 1),
        date(2027, 7, 1), date(2027, 12, 2), date(2028, 4, 24)]
