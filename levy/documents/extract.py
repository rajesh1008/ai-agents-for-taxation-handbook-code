"""Extraction: from a document to typed field values with provenance.

Two readers share one output type. The text-layer reader works on
born-digital PDFs (pdftotext -layout) by finding each box label and
reading the value printed under it. The vision reader sends a page image
to a vision-language model and asks for JSON with a value and a
self-reported confidence per field. Neither reader decides anything:
the checks and the router do.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal

from levy.documents.schema import DocSchema, coerce


@dataclass
class FieldValue:
    name: str
    value: object                 # typed value, or None if absent/unreadable
    raw: str | None
    confidence: float             # 0..1; 1.0 for a text layer read by anchor
    method: str                   # "text-layer" | "vlm" | "human"
    problem: str = ""             # coercion or reading problem, if any


@dataclass
class Extraction:
    doc_id: str
    form: str
    revision: int
    fields: dict = field(default_factory=dict)    # name -> FieldValue
    box12: list = field(default_factory=list)     # [(code, Decimal)]
    method: str = ""
    tokens: tuple = (0, 0)

    def value(self, name):
        fv = self.fields.get(name)
        return None if fv is None else fv.value

    def missing(self, s: DocSchema):
        return [n for n in s.required if self.value(n) is None]


# Label anchors for the W-2 layout used by levy.documents.synth.
W2_ANCHORS = {
    "employee_ssn_last4": r"a Employee's social security number",
    "employer_ein": r"b Employer identification number",
    "employer_name": r"c Employer's name",
    "wages": r"1 Wages, tips, other compensation",
    "fed_withholding": r"2 Federal income tax withheld",
    "employee_name": r"e/f Employee's name",
    "ss_wages": r"3 Social security wages",
    "ss_tax": r"4 Social security tax withheld",
    "medicare_wages": r"5 Medicare wages and tips",
    "medicare_tax": r"6 Medicare tax withheld",
    "state_withholding": r"17 State income tax",
    "local_wages": r"18 Local wages",
    "local_withholding": r"19 Local income tax",
}


def _under(lines, i, col, width=40):
    """First non-empty text on the lines below line i, starting near col."""
    for ln in lines[i + 1:i + 4]:
        seg = ln[max(0, col - 2):col + width].strip()
        if seg:
            return re.split(r"\s{3,}", seg)[0]
    return None


def from_text_layer(doc_id: str, text: str, s: DocSchema,
                    anchors=W2_ANCHORS) -> Extraction:
    lines = text.splitlines()
    ex = Extraction(doc_id, s.form, s.revision, method="text-layer")
    for name, pat in anchors.items():
        raw = None
        for i, ln in enumerate(lines):
            m = re.search(pat, ln)
            if m:
                raw = _under(lines, i, m.start())
                break
        spec = s.spec(name)
        if name == "employee_ssn_last4" and raw:
            raw = raw[-4:]
        try:
            val = coerce(spec, raw)
            ex.fields[name] = FieldValue(name, val, raw, 1.0 if val is not None
                                         else 0.0, "text-layer")
        except ValueError as e:
            ex.fields[name] = FieldValue(name, None, raw, 0.0, "text-layer", str(e))
    # box 12 lines look like "12a  D  8,400.00"; state line "IN  118,600.00"
    for m in re.finditer(r"12[a-d]\s+([A-Z]{1,2})\s+([\d,]+\.\d{2})", text):
        ex.box12.append((m.group(1), Decimal(m.group(2).replace(",", ""))))
    m = re.search(r"^\s*([A-Z]{2})\s+([\d,]+\.\d{2})\b", text, re.M)
    if m:
        ex.fields["state"] = FieldValue("state", m.group(1), m.group(1), 1.0,
                                        "text-layer")
        v = Decimal(m.group(2).replace(",", ""))
        ex.fields["state_wages"] = FieldValue("state_wages", v, m.group(2),
                                              1.0, "text-layer")
    return ex


VLM_SYSTEM = (
    "You read US wage statements for a tax firm. Report only what is "
    "printed. If a value is unreadable, cut off or covered, return null for "
    "it and say why; never infer a value from other boxes.")


def vlm_prompt(s: DocSchema) -> str:
    names = [f"{f.name} (box {f.box})" for f in s.fields
             if f.name not in ("box12", "box14", "box14a", "box14b")]
    return (
        f"Extract these fields from this {s.revision} Form {s.form} image: "
        + "; ".join(names) + ". Also list box 12 entries as [code, amount]. "
        "Return JSON only: {\"fields\": {name: {\"value\": string or null, "
        "\"confidence\": number 0-1, \"note\": string}}, \"box12\": "
        "[[code, amount]]}. Copy amounts exactly as printed, with commas "
        "and cents. For employee_ssn_last4 return the last four digits.")


def parse_vlm(doc_id: str, text: str, s: DocSchema, tokens=(0, 0)) -> Extraction:
    ex = Extraction(doc_id, s.form, s.revision, method="vlm", tokens=tokens)
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return ex
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return ex
    for name, d in (data.get("fields") or {}).items():
        if name not in s.names:
            continue
        if not isinstance(d, dict):
            d = {"value": d, "confidence": 0.5}
        raw = d.get("value")
        raw = None if raw is None else str(raw)
        conf = float(d.get("confidence") or 0.0)
        try:
            val = coerce(s.spec(name), raw)
            ex.fields[name] = FieldValue(name, val, raw, conf, "vlm",
                                         d.get("note", "") or "")
        except ValueError as e:
            ex.fields[name] = FieldValue(name, None, raw, 0.0, "vlm", str(e))
    for item in data.get("box12") or []:
        try:
            code, amt = item[0], coerce(s.spec("wages"), str(item[1]))
            ex.box12.append((str(code).strip().upper(), amt))
        except (ValueError, IndexError, TypeError):
            continue
    return ex


def read_image(llm, doc_id: str, image: bytes, s: DocSchema,
               media_type="image/png") -> Extraction:
    r = llm.complete_image(VLM_SYSTEM, vlm_prompt(s), image, media_type)
    return parse_vlm(doc_id, r.text, s, (r.input_tokens, r.output_tokens))


def score(ex: Extraction, truth: dict, names) -> dict:
    """Field-level comparison against ground truth."""
    out = {}
    for n in names:
        t, v = truth.get(n), ex.value(n)
        if isinstance(t, Decimal) and isinstance(v, Decimal):
            out[n] = t == v
        else:
            # names are matched to the client record after normalising
            # case and spacing, so the score does the same
            out[n] = (_norm(str(t)) == _norm(str(v)) if v is not None else False)
    return out


# ---------------------------------------------------------------- OCR reader
def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _label_score(label: str, text: str) -> float:
    from difflib import SequenceMatcher
    a, b = _norm(label), _norm(text)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b[:len(a) + 6]).ratio()


def ocr_tokens(image: bytes, engine=None):
    """Run RapidOCR (open-source, ONNX) and return [(x0, y0, x1, y1, text,
    score)]. The engine is created once and passed in by callers that read
    many pages."""
    if engine is None:
        from rapidocr_onnxruntime import RapidOCR
        engine = RapidOCR()
    res, _ = engine(image)
    out = []
    for box, text, sc in res or []:
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        out.append((min(xs), min(ys), max(xs), max(ys), text, float(sc)))
    return out


W2_LABELS = {
    "employee_ssn_last4": "a Employee's social security number",
    "employer_ein": "b Employer identification number (EIN)",
    "employer_name": "c Employer's name, address, and ZIP code",
    "wages": "1 Wages, tips, other compensation",
    "fed_withholding": "2 Federal income tax withheld",
    "employee_name": "e/f Employee's name, address, and ZIP code",
    "ss_wages": "3 Social security wages",
    "ss_tax": "4 Social security tax withheld",
    "medicare_wages": "5 Medicare wages and tips",
    "medicare_tax": "6 Medicare tax withheld",
    "state_wages": "16 State wages",
    "state_withholding": "17 State income tax",
    "local_wages": "18 Local wages, tips, etc.",
    "local_withholding": "19 Local income tax",
}


def from_ocr(doc_id: str, toks, s: DocSchema, labels=W2_LABELS,
             min_label=0.62) -> Extraction:
    """Layout anchoring over OCR tokens: find each printed box label, then
    take the token just below it whose left edge sits in the label's column.
    The OCR engine's own score becomes the field confidence."""
    ex = Extraction(doc_id, s.form, s.revision, method="ocr")
    used = set()
    for name, label in labels.items():
        best, bs = None, 0.0
        for i, t in enumerate(toks):
            sc = _label_score(label, t[4])
            if sc > bs:
                best, bs = i, sc
        spec = s.spec(name)
        if best is None or bs < min_label:
            ex.fields[name] = FieldValue(name, None, None, 0.0, "ocr",
                                         "label not found")
            continue
        used.add(best)
        lx0, ly0, lx1, ly1 = toks[best][:4]
        lh = max(ly1 - ly0, 4)
        reach = 10 if name == "state_wages" else 6   # shares cell 15's row
        cands = [t for j, t in enumerate(toks) if j != best
                 and t[1] > ly0 + 0.5 * lh and t[1] < ly1 + 3.2 * lh
                 and abs(t[0] - lx0) < reach * lh
                 and _label_score(label, t[4]) < min_label]
        if name == "state_wages":       # value shares a line with the state code
            cands = [t for t in cands if re.search(r"\d", t[4])]
        cands.sort(key=lambda t: (t[1], abs(t[0] - lx0)))
        if not cands:
            ex.fields[name] = FieldValue(name, None, None, 0.0, "ocr",
                                         "no value under label")
            continue
        t = cands[0]
        raw = t[4]
        if name == "employer_name":
            same = sorted([u for u in toks if abs(u[1] - t[1]) < lh * 0.6
                           and u[0] >= t[0]], key=lambda u: u[0])
            words, prev = [], None
            for u in same:            # walk right while the gaps stay small
                if prev is not None and u[0] - prev[2] > 2 * lh:
                    break
                words.append(u[4])
                prev = u
            raw = " ".join(words)
        if name == "employee_ssn_last4":
            raw = raw[-4:]
        if name == "state_wages":
            raw = re.sub(r"^[A-Z]{2}\s*", "", raw.strip())
        try:
            val = coerce(spec, raw)
            ex.fields[name] = FieldValue(name, val, raw, t[5], "ocr")
        except ValueError as e:
            ex.fields[name] = FieldValue(name, None, raw, 0.0, "ocr", str(e))
    for i, t in enumerate(toks):
        m = re.fullmatch(r"12([a-d])\s*([A-Z]{1,2})?\s*([\d,]+\.\d{2})?", t[4].strip())
        if not m:
            continue
        line = sorted([u for u in toks if abs(u[1] - t[1]) < 8 and u[0] > t[0]],
                      key=lambda u: u[0])
        code = m.group(2)
        amt = m.group(3)
        for u in line:
            if code is None and re.fullmatch(r"[A-Z]{1,2}", u[4].strip()):
                code = u[4].strip()
            elif amt is None and re.fullmatch(r"[\d,]+\.\d{2}", u[4].strip()):
                amt = u[4].strip()
        if amt:
            try:
                ex.box12.append((code or "?", coerce(s.spec("wages"), amt)))
            except ValueError:
                pass
    return ex


def preprocess(image: bytes, factor: float = 2.0) -> bytes:
    """Upscale, auto-contrast and sharpen a photo before OCR. Cheap, and
    often the difference between a misread digit and a right one."""
    import io
    from PIL import Image, ImageFilter, ImageOps
    im = Image.open(io.BytesIO(image)).convert("L")
    im = im.resize((int(im.width * factor), int(im.height * factor)),
                   Image.LANCZOS)
    im = ImageOps.autocontrast(im, cutoff=1)
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=160, threshold=2))
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()
