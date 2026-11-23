"""Synthetic tax documents for tests.

Every page carries a SYNTHETIC banner. The layout imitates the box grid of
a wage statement so that readers face the same problems (small labels,
two columns of money, codes beside amounts) without using a real form or
real data. Rendering needs reportlab and poppler's pdftoppm.
"""
from __future__ import annotations

import io
import random
import subprocess
import tempfile
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from levy.core.money import D, cents

SS_RATE, MED_RATE, ADDL_RATE = D("0.062"), D("0.0145"), D("0.009")
SS_BASE = {2025: D("176100"), 2026: D("184500")}


def money(x) -> str:
    return f"{Decimal(x):,.2f}"


@dataclass
class W2Data:
    employer_ein: str
    employer_name: str
    employer_addr: str
    employee_ssn_last4: str
    employee_name: str
    employee_addr: str
    wages: Decimal
    fed_withholding: Decimal
    ss_wages: Decimal
    ss_tax: Decimal
    medicare_wages: Decimal
    medicare_tax: Decimal
    box12: list = field(default_factory=list)     # [(code, amount)]
    box14: str = ""
    state: str = "IN"
    state_wages: Decimal = D(0)
    state_withholding: Decimal = D(0)
    local_wages: Decimal = D(0)
    local_withholding: Decimal = D(0)
    year: int = 2025

    def truth(self) -> dict:
        d = {k: getattr(self, k) for k in (
            "employer_ein", "employer_name", "employee_ssn_last4",
            "employee_name", "wages", "fed_withholding", "ss_wages",
            "ss_tax", "medicare_wages", "medicare_tax", "state_wages",
            "state_withholding", "local_wages", "local_withholding")}
        d["box12"] = [(c, D(a)) for c, a in self.box12]
        return d


def w2_from_pay(employer_ein, employer_name, employer_addr, ssn4, name, addr,
                gross, deferral_401k, pretax_125, fed, state_rate,
                local_rate, year=2025, box14="") -> W2Data:
    """Build a self-consistent W-2 from annual pay facts.

    Box 1 = gross - 401(k) - section 125; boxes 3 and 5 = gross - section
    125 (401(k) deferrals stay in FICA wages); box 3 is capped at the
    wage base; box 6 adds 0.9% on Medicare wages over $200,000.
    """
    gross, k, s125 = D(gross), D(deferral_401k), D(pretax_125)
    box1 = gross - k - s125
    fica = gross - s125
    box3 = min(fica, SS_BASE[year])
    box4 = cents(box3 * SS_RATE)
    box6 = cents(fica * MED_RATE) + cents(max(D(0), fica - D(200000)) * ADDL_RATE)
    b12 = [("D", k)] if k else []
    return W2Data(employer_ein, employer_name, employer_addr, ssn4, name, addr,
                  box1, D(fed), box3, box4, fica, box6, b12, box14, "IN",
                  box1, cents(box1 * D(state_rate)), box1,
                  cents(box1 * D(local_rate)), year)


def w2_pdf(w: W2Data) -> bytes:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    W, H = letter
    x0, y0, cw, rh = 36, H - 90, (W - 72) / 2, 34
    c.setFont("Helvetica-Bold", 9)
    c.drawString(x0, H - 40, f"SYNTHETIC TEST DOCUMENT - NOT AN IRS FORM"
                 f" - Wage and Tax Statement {w.year} (Copy B layout)")

    def cell(col, row, label, value, span=1, h=1):
        x, y = x0 + col * cw, y0 - row * rh
        c.rect(x, y - rh * h, cw * span, rh * h)
        c.setFont("Helvetica", 6.5)
        c.drawString(x + 3, y - 9, label)
        c.setFont("Courier-Bold", 10)
        lines = str(value).split("\n")
        for i, ln in enumerate(lines):
            c.drawString(x + 6, y - 21 - 11 * i, ln)

    cell(0, 0, "a Employee's social security number", f"XXX-XX-{w.employee_ssn_last4}")
    cell(1, 0, "b Employer identification number (EIN)", w.employer_ein)
    cell(0, 1, "c Employer's name, address, and ZIP code",
         f"{w.employer_name}\n{w.employer_addr}", h=2)
    cell(1, 1, "1 Wages, tips, other compensation", money(w.wages))
    cell(1, 2, "2 Federal income tax withheld", money(w.fed_withholding))
    cell(0, 3, "e/f Employee's name, address, and ZIP code",
         f"{w.employee_name}\n{w.employee_addr}", h=2)
    cell(1, 3, "3 Social security wages", money(w.ss_wages))
    cell(1, 4, "4 Social security tax withheld", money(w.ss_tax))
    cell(0, 5, "5 Medicare wages and tips", money(w.medicare_wages))
    cell(1, 5, "6 Medicare tax withheld", money(w.medicare_tax))
    b12 = "\n".join(f"12{'abcd'[i]}  {cd:<3} {money(a)}"
                    for i, (cd, a) in enumerate(w.box12)) or "12a"
    cell(0, 6, "12 See instructions for box 12 (code, amount)", b12, h=2)
    cell(1, 6, "14 Other", w.box14 or "", h=2)
    cell(0, 8, "15 State / Employer's state ID   16 State wages",
         f"{w.state}  {money(w.state_wages)}")
    cell(1, 8, "17 State income tax", money(w.state_withholding))
    cell(0, 9, "18 Local wages, tips, etc.", money(w.local_wages))
    cell(1, 9, "19 Local income tax", money(w.local_withholding))
    c.showPage()
    c.save()
    return buf.getvalue()


@dataclass
class PayStub:
    employer_name: str
    employee_name: str
    pay_date: str
    ytd_gross: Decimal
    ytd_401k: Decimal
    ytd_125: Decimal
    ytd_fed: Decimal
    ytd_ss: Decimal
    ytd_medicare: Decimal
    ein: str = ""                 # from the payroll record / prior-year W-2
    ssn_last4: str = ""           # from the client record
    ytd_state: Decimal | None = None
    ytd_local: Decimal | None = None


def stub_pdf(p: PayStub) -> bytes:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    W, H = letter
    c.setFont("Helvetica-Bold", 9)
    c.drawString(36, H - 40, "SYNTHETIC TEST DOCUMENT - earnings statement")
    c.setFont("Helvetica", 10)
    c.drawString(36, H - 70, f"{p.employer_name}    Pay date {p.pay_date}")
    c.drawString(36, H - 86, f"Employee: {p.employee_name}")
    rows = [("Gross pay YTD", p.ytd_gross), ("401(k) pre-tax YTD", p.ytd_401k),
            ("Section 125 health YTD", p.ytd_125),
            ("Federal income tax YTD", p.ytd_fed),
            ("Social security YTD", p.ytd_ss), ("Medicare YTD", p.ytd_medicare)]
    for i, (k, v) in enumerate(rows):
        c.drawString(36, H - 120 - 16 * i, k)
        c.drawRightString(300, H - 120 - 16 * i, money(v))
    c.showPage()
    c.save()
    return buf.getvalue()


def render_png(pdf: bytes, dpi: int = 110) -> bytes:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "doc.pdf"
        p.write_bytes(pdf)
        subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-singlefile",
                        str(p), str(Path(d) / "page")], check=True)
        return (Path(d) / "page.png").read_bytes()


def text_layer(pdf: bytes) -> str:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "doc.pdf"
        p.write_bytes(pdf)
        r = subprocess.run(["pdftotext", "-layout", str(p), "-"],
                           capture_output=True, text=True, check=True)
        return r.stdout


def degrade(png: bytes, seed: int = 0, angle: float = 4.0,
            blur: float = 1.1, quality: int = 30, scale: float = 0.62,
            glare: bool = True) -> bytes:
    """Imitate a phone photo: tilt, shrink, blur, a bright glare patch
    and heavy JPEG compression. Deterministic for a given seed."""
    from PIL import Image, ImageDraw, ImageFilter
    rnd = random.Random(seed)
    im = Image.open(io.BytesIO(png)).convert("L")
    im = im.rotate(rnd.uniform(-angle, angle), expand=True, fillcolor=200)
    im = im.resize((int(im.width * scale), int(im.height * scale)))
    im = im.filter(ImageFilter.GaussianBlur(blur))
    if glare:
        ov = Image.new("L", im.size, 0)
        dr = ImageDraw.Draw(ov)
        cx = rnd.randint(im.width // 3, im.width * 2 // 3)
        cy = rnd.randint(im.height // 6, im.height // 3)
        r = im.width // 7
        dr.ellipse((cx - r, cy - r // 2, cx + r, cy + r // 2), fill=150)
        ov = ov.filter(ImageFilter.GaussianBlur(r // 3))
        im = Image.composite(Image.new("L", im.size, 250), im, ov)
    out = io.BytesIO()
    im.convert("RGB").save(out, "JPEG", quality=quality)
    return out.getvalue()
