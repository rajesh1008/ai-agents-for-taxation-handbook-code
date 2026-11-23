# Chapter 15: Reading tax documents

Code for `levy.documents` and the chapter's story and experiment. All documents are
synthetic: every page carries the banner "SYNTHETIC TEST DOCUMENT - NOT AN IRS FORM",
and every name, EIN and SSN digit is invented.

| Script | What it shows |
|---|---|
| `fixtures.py` | Eight synthetic W-2s (the Carters and six Lakeview staff), pay stubs and the payroll register |
| `james_photo.py` | A photographed W-2: box 2 read as "26,811,40" is refused and routed to review |
| `run_experiment.py` | Eight W-2s read six ways (text layer and five image conditions) with RapidOCR and label anchoring; threshold sweep |
| `einvoice_demo.py` | India GST e-invoice: signed QR verified, printed total disagrees; a forged QR fails |
| `carters_readiness.py` | Readiness check against two imagined portal snapshots in February 2027 |

Run from `code/`, for example `python -m chapters.ch15_documents.james_photo`.

Requirements: `reportlab`, `Pillow`, `cryptography`, poppler (`pdftotext`, `pdftoppm`) and
`rapidocr_onnxruntime` for the OCR reader. The vision-model reader (`--vlm`) needs an
API key configured for `levy.llm`.

Results of the run recorded in the chapter are in `experiment_results.json` and
`experiment_output.txt`. Tests: `tests/test_documents.py`.
