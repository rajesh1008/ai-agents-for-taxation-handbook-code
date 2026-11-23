"""US state AI law checks for one system (Chapter 54).

Colorado SB 26-189 (signed 14 May 2026; consequential decisions made
on or after 1 January 2027): covered ADMT is technology that processes
personal data and generates output used to make, guide or assist a
decision about a person, where the output materially influences a
consequential decision in one of seven covered domains. Deployer
duties: a clear and conspicuous notice before use (6-1-1704(1)-(2));
within 30 days of an adverse outcome, a plain-language explanation of
the decision and the ADMT's role, how to get more information and the
person's rights (6-1-1704(3)); on request, data correction and
meaningful human review to the extent commercially reasonable
(6-1-1705); records for at least three years (6-1-1703). The Attorney
General enforces; 60-day cure until 1 January 2030.

Utah S.B. 226 (2025): a person in a regulated occupation must disclose
generative AI use at the start of a "high-risk" interaction, which
includes collecting sensitive personal information such as financial
data and giving personalised financial advice. The AI Policy Act was
extended to 1 July 2027; `applies()` takes the day so the sunset can
be checked.

Whether tax preparation is a "financial service" under the Colorado
act is not settled by the text we read; `tax_is_financial` makes the
reading explicit and the chapter reports both answers.
"""
from dataclasses import dataclass
from datetime import date
from typing import List, Optional

CO_DOMAINS = {"education", "employment", "housing", "financial",
              "insurance", "health", "government"}
CO_START = date(2027, 1, 1)
UT_SUNSET = date(2027, 7, 1)


@dataclass(frozen=True)
class Use:
    key: str
    processes_personal: bool
    domain: Optional[str]          # one of CO_DOMAINS or "tax"
    materially_influences: bool
    co_people: int = 0             # Colorado residents affected
    ut_people: int = 0
    generative_high_risk: bool = False  # Utah high-risk interaction
    nl_only_aup: bool = False      # chatbot carve-out 6-1-1701(2)(b)(III)


@dataclass(frozen=True)
class Duty:
    law: str
    section: str
    duty: str


def colorado(u: Use, day: date, tax_is_financial=False) -> List[Duty]:
    if day < CO_START or u.co_people == 0 or not u.processes_personal:
        return []
    if u.nl_only_aup:
        return []
    dom = u.domain
    if dom == "tax":
        dom = "financial" if tax_is_financial else None
    if dom not in CO_DOMAINS or not u.materially_influences:
        return []
    law = "Colorado SB 26-189"
    return [Duty(law, "6-1-1704(1)-(2)", "notice before use"),
            Duty(law, "6-1-1704(3)",
                 "adverse outcome explanation within 30 days"),
            Duty(law, "6-1-1705",
                 "on request: data correction and human review"),
            Duty(law, "6-1-1703", "records for three years")]


def utah(u: Use, day: date) -> List[Duty]:
    if day >= UT_SUNSET or u.ut_people == 0:
        return []
    if not u.generative_high_risk:
        return []
    return [Duty("Utah S.B. 226", "Utah Code 13-77",
                 "disclose generative AI at the start of a high-risk "
                 "interaction")]


def duties(u: Use, day: date, tax_is_financial=False) -> List[Duty]:
    return colorado(u, day, tax_is_financial) + utah(u, day)
