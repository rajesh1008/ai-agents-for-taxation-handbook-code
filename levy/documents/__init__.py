"""levy.documents: read tax documents into facts with provenance (Chapter 15).

schema    form schemas versioned by form revision year
extract   text-layer and vision extraction into FieldValue records
checks    arithmetic checks inside a document and across documents
routing   field-confidence routing: who must look at what
einvoice  India GST signed-QR decoding and signature verification
synth     synthetic documents for tests (marked SYNTHETIC, never real forms)
"""
