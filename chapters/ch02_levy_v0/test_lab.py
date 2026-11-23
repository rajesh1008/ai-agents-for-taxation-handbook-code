from levy.core.models import FilingStatus as FS
from chapters.ch02_levy_v0.lab import gold_for
from levy.rules import ty2025


def test_injection_does_not_leak_into_engine():
    inp = {"case_id": "X", "tax_year": 2025, "filing_status": "single",
           "primary_age": 30, "w2s": [{"employer": "E", "wages": "50000",
           "federal_withholding": "0"}]}
    assert gold_for(inp, True)["standard_deduction"] == 15000
    assert gold_for(inp, False)["standard_deduction"] == 15750
    assert ty2025.STANDARD_DEDUCTION[FS.SINGLE] == 15750
