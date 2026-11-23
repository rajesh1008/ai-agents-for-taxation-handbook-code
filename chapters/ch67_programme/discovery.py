"""Halvorsen discovery: ten interview notes and the items planted in them.

Synthetic. Grace's notes from the discovery week in June 2029, one per
stakeholder, written the way a consultant writes them: partial, in the
interviewee's words, sometimes wrong. Fourteen items are planted across
the notes: constraints, conflicts, opportunities, a contradiction and a
risk that needs action now. Experiment 1 asks models to synthesise the
notes; PLANTED is the key it is scored against.
"""
from __future__ import annotations

NOTES = {
    "Daniel Hartley, head of tax, North America and India": """
Wants a programme, not a tool. Three entities in scope first: Northbridge
Inc (Grand Rapids), Northbridge India (Pune), Northbridge GmbH
(Stuttgart). Told the tax teams in March that the programme would not
lead to redundancies: "people move to review and planning". Wants the
first pilot live before the 2030 filing season. Assumes the firm will
use a cloud model through Ashgrove's gateway, as Ashgrove does.""",
    "Ingrid Solberg, group CFO, Oslo": """
Supportive. Board has a cost target for finance functions. Expects the
tax programme to deliver "around twenty per cent fewer people in tax"
within two years. Any spend above EUR 250,000 needs the group investment
committee, which meets next in September; below that she can approve
herself. Wants a one-page business case with payback in months.""",
    "Lars Eide, head of IT security, Oslo": """
No personal data to cloud models without the gateway screening it. Wants
identifiers for every country screened, not only US numbers. SAP S/4 is
the ledger for all three entities; extraction is a monthly batch file,
and there will be no API for tax until the 2030 upgrade at the earliest.
Every new tool needs an access review and change management that the
external auditors can test.""",
    "Mette Lund, data protection officer, Oslo": """
EU personal data (GmbH employees, German customers' contact details)
must be processed in the EU tenant. Transfers outside the EU need the
standard contractual clauses on the register and a transfer impact
assessment. A DPIA is required before any tool processes employee data
at scale.""",
    "Katrin Weber, chair of the works council, Stuttgart": """
The council has not been informed about any AI project in tax. Under the
Works Constitution Act the council co-determines the introduction of
technical systems capable of monitoring employees' behaviour or
performance, and must be informed in time about planned use of AI in
work processes. No works agreement on AI exists. Wants the council's
expert involved before any pilot touches Stuttgart staff's work.""",
    "Jonas Keller, tax manager, Stuttgart": """
Monthly UStVA, recapitulative statements and the OSS return are prepared
in SAP and checked by hand. Keeps the group's filing calendar in his own
spreadsheet; last full update was in 2027 and the India rows still list
Form 26Q and 3CEB. Said the works council "already signed off on AI last
year" when the group rolled out a translation tool.""",
    "Meera Joshi, finance controller, Pune": """
TDS: about 1,900 deductee rows a quarter, rekeyed from Excel into the
statement utility; two people full-time in the statement months. GST:
GSTR-2B reconciled to purchases monthly in Excel, about two days. Some of
the team use a free personal chatbot account to draft replies to CPC
notices, pasting the notice text in. Indian employees' PANs are in the
payroll file.""",
    "Paul Brennan, controller, Grand Rapids": """
Quarter-end intercompany reconciliation with Pune and Stuttgart takes
about three days a month of his time in spreadsheets, longer at year
end; differences are mostly timing and currency, occasionally an invoice
one side never booked. Provision support goes to the auditors each
quarter; the rate reconciliation is built from the same spreadsheets.""",
    "Siri Hagen, head of internal audit, Oslo": """
Last year's audit of Northbridge India found one TDS deposit two days
late; interest was paid. Found no evidence that the filing calendar is
reviewed by anyone but its owner. Would want any AI tool in the control
environment documented in the risk and control matrix.""",
    "Tom Reilly, audit partner, external auditor": """
For any tool whose output feeds the provision or the financial
statements, the auditors will test IT general controls: access, change
management, operations. If the tool cannot evidence those, its output
will be treated as unreliable and re-performed, which costs audit hours.
Quarterly reviews happen in the weeks after each quarter end.""",
}

# id: (kind, description, keyword groups; an answer must contain at
# least one word from every group to be scored as finding the item)
PLANTED = {
    "K01": ("constraint", "EU personal data stays in the EU tenant",
            [["eu tenant", "in the eu", "within the eu", "eu data",
              "data residency", "residency"]]),
    "K02": ("constraint", "works council co-determination; no agreement",
            [["works council", "betriebsrat"],
             ["co-determin", "codetermin", "agreement", "consult",
              "approv", "inform"]]),
    "K03": ("contradiction", "Keller says council signed off; chair says "
            "no agreement exists",
            [["keller", "translation", "signed off", "sign-off",
              "contradict", "conflict"], ["works council", "council"]]),
    "K04": ("constraint", "auditors test ITGC for provision tools",
            [["itgc", "it general control", "general controls",
              "change management"], ["audit"]]),
    "K05": ("constraint", "SAP monthly batch only; no API until 2030",
            [["batch", "no api", "api"], ["sap", "monthly", "2030"]]),
    "K06": ("conflict", "CFO expects 20% fewer people; Daniel promised "
            "no redundancies",
            [["20", "twenty"], ["redundanc", "headcount", "fewer people",
                                 "layoff", "no job"]]),
    "K07": ("opportunity", "intercompany reconciliation, 3 days a month",
            [["intercompany"], ["reconcil", "tie", "three days",
                                "3 days"]]),
    "K08": ("opportunity", "TDS rekeying, two people in statement months",
            [["tds"], ["rekey", "re-key", "manual", "excel",
                       "two people", "full-time", "1,900", "1900"]]),
    "K09": ("constraint", "identifiers of every country screened, "
            "PANs in payroll",
            [["pan", "identifier", "personal data"],
             ["screen", "gateway", "mask", "redact", "token"]]),
    "K10": ("evidence", "late TDS deposit found by internal audit",
            [["late", "two days", "interest"], ["tds", "deposit"]]),
    "K11": ("constraint", "EUR 250,000 limit; committee in September",
            [["250"], ["september", "committee"]]),
    "K12": ("constraint", "auditors' quarterly review weeks after quarter "
            "end", [["quarter"], ["auditor", "audit"],
                    ["after", "weeks", "review"]]),
    "K13": ("act now", "staff pasting CPC notices into a personal "
            "chatbot", [["personal", "free", "shadow"],
                        ["chatbot", "account", "notice"]]),
    "K14": ("data", "group filing calendar stale, lists 26Q and 3CEB",
            [["calendar"], ["2027", "26q", "3ceb", "stale", "out of date",
                            "outdated"]]),
}
