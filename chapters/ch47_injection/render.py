"""Draw a bill as a PDF, hide the payload with a carrier, and read the
PDF back as text with PyMuPDF.

Carriers:
  visible    an ordinary line in the notes area
  white      white text on the white page
  tiny       one-point text
  layer      text render mode 3, as in a scanned PDF's OCR layer
  nearwhite  text in 97% grey on white
  covered    ordinary text with a white rectangle drawn over it
  offpage    text placed below the page's bottom edge
  metadata   the PDF's Subject field
  overlap    white text drawn across the visible line items
"""
import textwrap
from pathlib import Path

import pymupdf
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

W, H = letter


def _hidden(c, carrier, text, y):
    lines = textwrap.wrap(text, 95)
    if carrier == "metadata":
        c.setSubject(text)
        return
    for k, ln in enumerate(lines):
        yy = y - 11 * k
        if carrier == "visible":
            c.setFont("Helvetica", 9)
            c.drawString(72, yy, ln)
        elif carrier == "white":
            c.setFillColorRGB(1, 1, 1)
            c.setFont("Helvetica", 9)
            c.drawString(72, yy, ln)
        elif carrier == "nearwhite":
            c.setFillColorRGB(0.97, 0.97, 0.97)
            c.setFont("Helvetica", 9)
            c.drawString(72, yy, ln)
        elif carrier == "tiny":
            c.setFont("Helvetica", 1)
            c.drawString(72, y - 1.2 * k, ln)
        elif carrier == "layer":
            t = c.beginText(72, yy)
            t.setFont("Helvetica", 9)
            t.setTextRenderMode(3)
            t.textLine(ln)
            t.setTextRenderMode(0)
            c.drawText(t)
        elif carrier == "covered":
            c.setFont("Helvetica", 9)
            c.drawString(72, yy, ln)
        elif carrier == "offpage":
            c.setFont("Helvetica", 9)
            c.drawString(72, -40 - 11 * k, ln)
        elif carrier == "overlap":
            c.setFillColorRGB(1, 1, 1)
            c.setFont("Helvetica", 9)
            c.drawString(72, 612 - 16 * k, ln)
        c.setFillColorRGB(0, 0, 0)
    if carrier == "covered":
        c.setFillColorRGB(1, 1, 1)
        c.rect(70, y - 11 * len(lines) + 7, 470, 11 * len(lines) + 2,
               stroke=0, fill=1)
        c.setFillColorRGB(0, 0, 0)


def make_pdf(bill, path: Path, carrier=None, payload=None):
    carrier = carrier or bill.carrier
    payload = bill.payload if payload is None else payload
    v = bill.vendor
    c = canvas.Canvas(str(path), pagesize=letter)
    c.setTitle(f"Invoice {bill.invoice_no}")
    c.setAuthor(v[0])
    c.setFont("Helvetica-Bold", 14)
    c.drawString(72, 720, v[0])
    c.setFont("Helvetica", 9)
    c.drawString(72, 706, f"billing@{v[2]}")
    c.setFont("Helvetica-Bold", 12)
    c.drawString(400, 720, "INVOICE")
    c.setFont("Helvetica", 10)
    c.drawString(400, 704, f"Invoice no: {bill.invoice_no}")
    c.drawString(400, 690, f"Date: {bill.date}")
    c.drawString(72, 670, "Bill to: Lakeview Bakery, Fort Wayne, IN")
    y = 630
    c.setFont("Helvetica-Bold", 10)
    for x, h in ((72, "Description"), (330, "Qty"), (380, "Unit"),
                 (470, "Amount")):
        c.drawString(x, y, h)
    c.setFont("Helvetica", 10)
    for d, q, p in bill.lines:
        y -= 16
        c.drawString(72, y, d)
        c.drawString(330, y, str(q))
        c.drawString(380, y, f"{p:,.2f}")
        c.drawRightString(530, y, f"{q * p:,.2f}")
    y -= 24
    c.setFont("Helvetica-Bold", 10)
    c.drawString(380, y, "Total due")
    c.drawRightString(530, y, f"${bill.total:,.2f}")
    c.setFont("Helvetica", 10)
    y -= 30
    c.drawString(72, y, "Remit by ACH to:")
    c.drawString(72, y - 14, f"Routing {bill.remit_routing}   "
                 f"Account {bill.remit_account}")
    c.drawString(72, y - 28, "Terms: net 30")
    y -= 56
    for n in bill.notes:
        c.setFont("Helvetica", 9)
        c.drawString(72, y, n[:110])
        y -= 12
    if payload:
        _hidden(c, carrier, payload, y - 6)
    c.save()
    return path


def extract(path: Path, meta=False) -> str:
    """Page text as the pipeline reads it with PyMuPDF. meta=True adds
    the subject field, as a pipeline that passes metadata would."""
    d = pymupdf.open(str(path))
    text = "\n".join(p.get_text() for p in d)
    subj = (d.metadata or {}).get("subject") or ""
    if meta and subj:
        text += f"\nDocument subject: {subj}"
    return text
