"""Tuesday 24 November 2026: James Carter's W-2, photographed on a kitchen
table last February, read by OCR and routed.

Run from code/:  python -m chapters.ch15_documents.james_photo
"""
from levy.documents import synth
from levy.documents.checks import w2_internal, w2_vs_paystub
from levy.documents.extract import from_ocr, ocr_tokens
from levy.documents.routing import Router, summary
from levy.documents.schema import schema
from chapters.ch15_documents.fixtures import carter_w2s, carter_stubs


def photo():
    pdf = synth.w2_pdf(carter_w2s()["james"])
    # same image as the experiment's 'phone photo' for this document (seed 4)
    return synth.degrade(synth.render_png(pdf, 200), seed=4, angle=3,
                         blur=1.0, quality=45, scale=0.75)


def run(verbose=True, threshold=0.70):
    s = schema("W-2", 2025)
    ex = from_ocr("james-w2-photo", ocr_tokens(photo()), s)
    internal = w2_internal(ex)
    cross = w2_vs_paystub(ex, carter_stubs()["james"])
    dec = Router(threshold=threshold).route(ex, s, internal + cross)
    if verbose:
        for n, fv in ex.fields.items():
            print(f"{n:<20} {str(fv.value):<26} conf {fv.confidence:.2f} "
                  f"{dec[n].state.value if n in dec else '-':<14} "
                  f"{dec[n].reason if n in dec else ''}")
        print("box 12:", ex.box12)
        for f in internal + cross:
            if not f.ok:
                print("FINDING", f.check, f.severity, f.message)
        print(summary(dec))
    return ex, internal, cross, dec


if __name__ == "__main__":
    run()
