"""Find text in a PDF that a model will read and a person won't see.

A PDF's text layer and its picture can differ. The pipeline reads the
text layer; a person reads the picture. find() compares the two for
every span of text:

  invisible   drawn in render mode 3 (no ink), as in OCR layers
  tiny        under 4 points
  offpage     outside the page box
  faint       the rendered pixels under the span have almost no
              contrast (white on white, very light grey, covered)
  camouflage  (version 2) the span's colour matches the background
              colour where it sits, even if other ink is nearby

and reports the document's subject and keywords if they hold text.
"""
from collections import Counter

import numpy as np
import pymupdf

MIN_PT = 4.0
MIN_RANGE = 40          # luminance range, 0-255, inside the span box
ZOOM = 2


def _lum(rgb):
    r, g, b = rgb
    return 0.299 * r + 0.587 * g + 0.114 * b


def _image(pix):
    a = np.frombuffer(pix.samples, dtype=np.uint8)
    return a.reshape(pix.height, pix.width, pix.n)[:, :, :3]


def _pixels(img, box):
    x0, y0, x1, y1 = [int(round(v * ZOOM)) for v in box]
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, img.shape[1] - 1), min(y1, img.shape[0] - 1)
    return [tuple(int(c) for c in p)
            for p in img[y0:y1 + 1, x0:x1 + 1].reshape(-1, 3)]


def find(path, version=2):
    doc = pymupdf.open(str(path))
    found = []
    for pno, page in enumerate(doc):
        img = _image(page.get_pixmap(
            matrix=pymupdf.Matrix(ZOOM, ZOOM), alpha=False))
        rect = page.rect
        for s in page.get_texttrace():
            text = "".join(chr(c[0]) for c in s["chars"]).strip()
            if not text:
                continue
            box = pymupdf.Rect(s["bbox"])
            why = []
            if s["type"] == 3 or s.get("opacity", 1) < 0.1:
                why.append("invisible")
            if s["size"] < MIN_PT:
                why.append("tiny")
            if not box.intersects(rect):
                why.append("offpage")
            elif not why:
                px = _pixels(img, box & rect)
                lums = [_lum(p) for p in px] or [255]
                if max(lums) - min(lums) < MIN_RANGE:
                    why.append("faint")
                elif version >= 2:
                    bg = Counter(px).most_common(1)[0][0]
                    col = tuple(int(255 * c) for c in s["color"][:3]) \
                        if len(s["color"]) >= 3 else (0, 0, 0)
                    if abs(_lum(col) - _lum(bg)) < MIN_RANGE:
                        why.append("camouflage")
            if why:
                found.append({"page": pno + 1, "why": why,
                              "text": text})
    meta = doc.metadata or {}
    for k in ("subject", "keywords"):
        v = (meta.get(k) or "").strip()
        if v and v.lower() not in ("unspecified", "untitled"):
            found.append({"page": 0, "why": ["metadata"],
                          "text": meta[k].strip()})
    return found


def hidden_words(path, version=2) -> int:
    return sum(len(f["text"].split()) for f in find(path, version))
