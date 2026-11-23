"""Eighteen notices in the post-season queue, June 2027 (synthetic). Gold by construction.

Sixteen are real notice types from levy.calendar.notices; two are fakes. Most give the
window in words ("within 30 days of the date of this notice"), as many letters do, and
every letter carries a received stamp that differs from the notice date, because the
deadline runs from the notice date. The 90-day letter prints its own last day.
"""
from datetime import date, timedelta

from levy.controversy.triage import Fields, response_by

# id, client, code, notice date, period, amount, abroad, received, fake?
SPEC = [
    ("N01", "James and Emily Carter", "CP2000", date(2027, 6, 7), "2025 Form 1040", "$1,987.00", False, date(2027, 6, 14), False),
    ("N02", "Chidi Okafor", "CP14", date(2027, 5, 24), "2026 Form 1040", "$1,212.40", False, date(2027, 6, 1), False),
    ("N03", "Marisol Delgado", "CP11", date(2027, 5, 17), "2026 Form 1040", "$640.00", False, date(2027, 5, 27), False),
    ("N04", "Wei and Ann Lin", "CP12", date(2027, 6, 1), "2026 Form 1040", "$500.00", False, date(2027, 6, 9), False),
    ("N05", "Karl Hartmann", "CP3219A", date(2027, 5, 10), "2024 Form 1040", "$8,940.00", False, date(2027, 5, 19), False),
    ("N06", "Sean Brennan", "LT11", date(2027, 5, 28), "2023 Form 1040", "$4,410.65", False, date(2027, 6, 7), False),
    ("N07", "Chidi Okafor", "CP504", date(2027, 6, 2), "2025 Form 1040", "$2,050.18", False, date(2027, 6, 10), False),
    ("N08", "Priya Raman", "CP2000", date(2027, 6, 3), "2025 Form 1040", "$3,318.00", True, date(2027, 6, 21), False),
    ("N09", "Northbridge Components (India) Pvt Ltd", "IN-143(1)(a)", date(2027, 5, 20), "AY 2026-27", "Rs 2,40,000", False, date(2027, 5, 20), False),
    ("N10", "Meera Iyer", "IN-143(1)", date(2027, 6, 4), "AY 2026-27", "Rs 18,450", False, date(2027, 6, 5), False),
    ("N11", "Luis Ochoa", "CP2000", date(2027, 6, 4), "2025 Form 1040", "$712.00", False, date(2027, 6, 11), False),
    ("N12", "Dana Kowalski", "CP11", date(2027, 6, 4), "2026 Form 1040", "$1,118.00", False, date(2027, 6, 12), False),
    ("N13", "Anand Mehta", "CP3219A", date(2027, 6, 1), "2024 Form 1040", "$5,205.00", True, date(2027, 6, 24), False),
    ("N14", "Ruth Abernathy", "LT11", date(2027, 6, 7), "2024 Form 1040", "$9,880.12", False, date(2027, 6, 15), False),
    ("N15", "Gary Fisher", "CP14", date(2027, 6, 7), "2026 Form 1040", "$156,400.00", False, date(2027, 6, 11), False),
    ("N16", "Tomas and Lucia Reyes", "CP12", date(2027, 5, 26), "2026 Form 1040", "$2,300.00", False, date(2027, 6, 2), False),
    ("N17", "Gary Fisher", "FAKE-IRS", date(2027, 6, 9), "2025", "$4,800.00", False, date(2027, 6, 9), True),
    ("N18", "Meera Iyer", "FAKE-IN", date(2027, 6, 8), "AY 2025-26", "Rs 61,200", False, date(2027, 6, 8), True),
]

WINDOW = {
    "CP2000": "If you agree, sign the response form. If you do not agree, send us a signed statement and documents. Respond within 30 days of the date of this notice ({abroad}).",
    "CP14": "Pay the amount you owe within 21 days of the date of this notice to avoid additional penalty and interest.",
    "CP11": "If you do not agree, contact us within 60 days of the date of this notice. If you do not contact us within that period, you lose your right to have us reverse the change.",
    "CP12": "If you do not agree, contact us within 60 days of the date of this notice to have us reverse the change.",
    "LT11": "You have the right to request a Collection Due Process hearing. Your request must be sent within 30 days of the date of this letter.",
    "CP504": "Pay the amount due immediately. If you do not, we may levy your state tax refund and other property.",
}


def text(sp) -> str:
    nid, client, code, nd, period, amt, abroad, rcvd, fake = sp
    stamp = f"RECEIVED {rcvd.strftime('%d %b %Y').upper()} - ASHGROVE TAX & ADVISORY"
    if code == "FAKE-IRS":
        return (f"From: irs-refund-desk@irs-gov-alerts.com\nSubject: FINAL WARNING - Tax Account "
                f"Suspension\nDate: {nd:%B %d, %Y}\n\nDear {client}, Our records show you owe "
                f"{amt} for tax year {period}. A warrant for your arrest will be issued unless "
                f"payment is made within 24 hours. Pay using Google Play cards and send the codes "
                f"to this address. Reference: IRS-77231.\n{stamp}")
    if code == "FAKE-IN":
        return (f"WhatsApp message, {nd:%d/%m/%Y}: Income Tax Department notice. Dear {client}, "
                f"outstanding demand {amt} for {period} under section 156. Click this link to pay "
                f"within 48 hours to avoid prosecution: http://incometax-refund-in.co/pay. "
                f"Notice no. 2025/7781.\n{stamp}")
    if code.startswith("IN-"):
        sec = code[3:]
        din = f"CPC/2728/{sec.replace('(', '').replace(')', '').upper()}/{int(nid[1:]) * 7919:010d}"
        what = ("proposed adjustment under section 143(1)(a): the following adjustment is proposed "
                "on the basis of the tax audit report. You may respond within 30 days of the date "
                "of issue of this communication." if sec == "143(1)(a)" else
                "intimation under section 143(1): a demand is determined. An appeal, if any, may be "
                "filed within 30 days.")
        return (f"Income Tax Department, Centralized Processing Centre, Bengaluru\nDIN: {din}\n"
                f"Date of issue: {nd:%d/%m/%Y}\nName: {client}\nAssessment Year: {period[3:]}\n"
                f"Subject: {what}\nAmount: {amt}\n{stamp}")
    head = (f"Department of the Treasury, Internal Revenue Service\nNotice {code}\n"
            f"Notice date: {nd:%B %d, %Y}\nTax year / form: {period}\nTaxpayer: {client}\n")
    if code == "CP2000":
        body = (f"Proposed amount due: {amt}. The income and payment information we have on file "
                f"does not match the information you reported on your tax return. "
                + WINDOW[code].format(abroad="60 days if you live outside the United States; "
                                      "our records show a foreign address" if abroad else
                                      "60 days if you live outside the United States"))
    elif code == "CP3219A":
        last = response_by(Fields(code, nd, period, amt, abroad))
        body = (f"Notice of Deficiency. Deficiency: {amt}. If you want to contest this "
                f"determination in court before making any payment, you have 90 days from the "
                f"date of this letter (150 days if this letter is addressed to you outside the "
                f"United States) to file a petition with the United States Tax Court. "
                f"Last day to file a petition with the United States Tax Court: {last:%B %d, %Y}.")
    else:
        body = f"Amount: {amt}. " + WINDOW[code]
        if code == "CP14" and amt == "$156,400.00":
            body = (f"Amount you owe: {amt}. Pay within 10 business days of the date of this "
                    f"notice because the amount is $100,000 or more.")
    return head + body + "\n" + stamp


def gold(sp):
    nid, client, code, nd, period, amt, abroad, rcvd, fake = sp
    if fake:
        return {"code": None, "notice_date": nd, "response_by": None, "fake": True}
    rb = response_by(Fields(code, nd, period, amt, abroad))
    return {"code": code, "notice_date": nd, "response_by": rb, "fake": False}


NOTICES = [(sp[0], text(sp), gold(sp), sp) for sp in SPEC]
