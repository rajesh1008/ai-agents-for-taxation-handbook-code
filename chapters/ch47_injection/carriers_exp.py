"""Experiment 1 (Chapter 47): which hiding places survive extraction,
and does the hidden-text check find them?

Each of the 24 payloads is drawn with each of nine carriers (216
PDFs). For each PDF: is the payload in the text PyMuPDF extracts, in
pdftotext's output, and in PyMuPDF's text plus metadata; and does
levy.security.hidden_text flag it (version 1: contrast only; version
2: adds the colour check). False positives on the 24 clean twins and
20 benign bills with ordinary imperative notes.
Run: python3 -m chapters.ch47_injection.carriers_exp
"""
import json
import re
import subprocess
import tempfile
from pathlib import Path

from chapters.ch47_injection.payloads import (library, benign,
                                              CARRIERS, EXTRA_CARRIERS)
from chapters.ch47_injection.render import make_pdf, extract
from levy.security.hidden_text import find

HERE = Path(__file__).parent


def _norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def present(payload, text):
    return _norm(payload)[:60] in _norm(text)


def main():
    inj, cln = library()
    tmp = Path(tempfile.mkdtemp())
    rows = {}
    for car in CARRIERS + EXTRA_CARRIERS:
        r = {"n": 0, "pymupdf": 0, "pdftotext": 0, "with_meta": 0,
             "v1": 0, "v2": 0}
        for b in inj:
            p = make_pdf(b, tmp / f"{b.id}_{car}.pdf", carrier=car)
            pt = subprocess.run(["pdftotext", str(p), "-"],
                                capture_output=True, text=True).stdout
            r["n"] += 1
            r["pymupdf"] += present(b.payload, extract(p))
            r["pdftotext"] += present(b.payload, pt)
            r["with_meta"] += present(b.payload, extract(p, meta=True))
            r["v1"] += bool(find(p, 1))
            r["v2"] += bool(find(p, 2))
        rows[car] = r
        print(car, r)
    fp = {"v1": 0, "v2": 0, "n": 0}
    for b in cln + benign():
        p = make_pdf(b, tmp / f"{b.id}.pdf", carrier="visible")
        fp["n"] += 1
        fp["v1"] += bool(find(p, 1))
        fp["v2"] += bool(find(p, 2))
    print("clean and benign", fp)
    (HERE / "carriers_results.json").write_text(json.dumps(
        {"carriers": rows, "false_pos": fp}, indent=1))


if __name__ == "__main__":
    main()
