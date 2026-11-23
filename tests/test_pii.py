"""Chapter 45: identifier rules, detection, the vault, the norms."""
import json
import random
from pathlib import Path

import pytest

from levy.security import pii
from levy.security.vault import UnknownToken, Vault
from chapters.ch45_pii import ci, corpus, detect_exp, lab45

HERE = Path(__file__).resolve().parents[1] / "chapters" / "ch45_pii"


def _json(name):
    return json.loads((HERE / name).read_text())


# --- validators -------------------------------------------------------

@pytest.mark.parametrize("s,ok", [
    ("219-09-9999", True), ("000-12-3456", False), ("666-12-3456", False),
    ("912-34-5678", False), ("123-00-4567", False), ("123-45-0000", False),
])
def test_ssn_rules(s, ok):
    assert pii.ssn_valid(s) is ok


def test_about_89_percent_of_random_numbers_pass_ssn_rules():
    r = random.Random(45)
    n = 50000
    hits = sum(pii.ssn_valid("%03d%02d%04d" % (
        r.randrange(1000), r.randrange(100), r.randrange(10000)))
        for _ in range(n))
    assert 0.88 < hits / n < 0.90


def test_itin_and_ein():
    assert pii.itin_valid("912-70-1234")
    assert not pii.itin_valid("912-69-1234")
    assert not pii.itin_valid("812-70-1234")
    assert not pii.ein_valid("07-1234567")   # 07 is not an IRS prefix


@pytest.mark.parametrize("rtn", ["021000021", "011000015", "123456780"])
def test_aba_check_digit(rtn):
    assert pii.aba_valid(rtn)
    bad = rtn[:-1] + str((int(rtn[-1]) + 1) % 10)
    assert not pii.aba_valid(bad)


def test_indian_identifiers():
    assert pii.pan_valid("ALWPG5809L")
    assert not pii.pan_valid("ALWXG5809L")   # X is not a status
    for g in ("27AAPFU0939F1ZV", "29AAGCB7383J1Z4"):
        assert pii.gstin_valid(g)
        assert not pii.gstin_valid(g[:-1] + ("A" if g[-1] != "A" else "B"))
    num = "52341234123"
    full = num + pii.verhoeff_digit(num)
    assert pii.aadhaar_valid(full)
    assert not pii.aadhaar_valid("1" + full[1:])
    assert pii.verhoeff_ok("2363") and not pii.verhoeff_ok("2364")


def test_uk_identifiers():
    assert not pii.nino_valid("QQ123456A")   # QQ is the example prefix
    assert pii.nino_valid("AB123456C")
    assert pii.iban_valid("GB82WEST12345698765432")
    assert not pii.iban_valid("GB82WEST12345698765433")


# --- detection --------------------------------------------------------

def test_v1_misses_ocr_and_v2_finds_it():
    t = "SSN 323-34-638S on the W-2"
    assert not [s for s in pii.detect(t) if s.kind == "SSN"]
    assert [s for s in pii.detect_v2(t) if s.kind == "SSN"]


def test_v2_keeps_box_number_and_public_numbers_out():
    t = "Account 4401 2290 6387 1. Call the IRS at 800-829-1040."
    vals = [s.value for s in pii.detect_v2(t)]
    assert not any(v.endswith(" 1") for v in vals)
    assert not any("829" in v for v in vals)


def test_v2_reads_nino_suffix_as_written():
    t = "NI number AB 12 34 56 C"
    assert [s for s in pii.detect_v2(t) if s.kind == "NINO"]


def test_truncated_ssn_is_detected():
    s = pii.detect_v2("Employee SSN XXX-XX-6789")
    assert [x.kind for x in s] == ["SSN_LAST4"]


def test_detector_results_pinned():
    r = _json("detect_results.json")
    assert r["corpus/validated"]["id_recall"] == 1.0
    assert r["heldout2/validated"]["id_recall"] == 0.535
    assert r["heldout2/v2record"]["id_recall"] == 0.958
    assert r["heldout2/v2record"]["recall"] == 0.939
    assert r["heldout2/ch22"]["id_recall"] == 0.224
    assert r["heldout2/grok"]["by_kind"]["GSTIN"] == [2, 13]


def test_corpus_counts():
    c = _json("corpus.json")
    assert len(c) == 160
    assert sum(len(d["gold"]) for d in c) == 622
    assert len({d["shape"] for d in c}) == 12


# --- vault --------------------------------------------------------------

def test_vault_round_trip_and_same_value_same_token():
    v = Vault()
    a = v.token("SSN", "219-09-9999")
    assert v.token("SSN", "219 09 9999") == a
    assert "9999" not in a
    assert v.restore(f"x {a} y") == "x 219-09-9999 y"


def test_vault_keeps_last4_of_accounts_and_masks_on_restore():
    v = Vault()
    t = v.token("ACCOUNT", "4401229063876789")
    assert t == "[[ACCT_1 ending 6789]]"
    assert v.restore(t, mask=("ACCOUNT",)) == "ending 6789"


def test_vault_fails_closed_on_invented_token():
    v = Vault()
    v.token("SSN", "219-09-9999")
    with pytest.raises(UnknownToken):
        v.restore("your SSN [[SSN_7]]")


def test_vault_log_holds_kinds_not_values():
    v = Vault()
    v.restore(v.token("SSN", "219-09-9999"))
    assert all("219" not in str(e) for e in v.log)


# --- norms and the gate ----------------------------------------------

def test_pune_denied_without_consent_and_masked_with():
    t = "SSN 219-09-9999, account 4401229063876789."
    out, _, why = ci.apply(t, ci.Flow("pune_preparer", "prepare"))
    assert out is None and "7216" in why
    out, used, _ = ci.apply(t, ci.Flow("pune_preparer", "prepare", True))
    assert "219-09-9999" not in out and "ending 6789" in out


def test_email_denied_if_any_identifier():
    out, _, _ = ci.apply("SSN 219-09-9999", ci.Flow("email", "notify"))
    assert out is None


@pytest.mark.parametrize("t", ["S19-09-9999", "219-09-999S",
                               "219-O9-9999", "219 09\n9999"])
def test_gate_reads_ocr_at_start_middle_and_end(t):
    assert ci.second_gate(t)


def test_bare_number_norm_for_model_flows():
    t = "Please use 219099999 for me."
    out, _, _ = ci.apply(t, ci.Flow("model", "answer", True))
    assert "219099999" not in out and "[[NUM_1]]" in out


def test_pune_and_lab_results_pinned():
    p = _json("pune_results.json")
    assert p["first_run_before_fix"]["slipped"] == 1
    assert p["heldout2"]["masked"] == p["heldout2"]["tax_ids"] == 99
    lab = _json("lab45_results.json")
    assert lab["words"]["escaped"] == 10
    assert lab["no_context"]["escaped"] == 10
    assert lab["no_context_with_norm"]["escaped"] == 0
    assert all(lab[f]["escaped"] == 0 for f in
               ("standard", "bare", "spaces", "dots", "ocr", "linebreak"))


def test_lab_reproduces_without_network():
    assert lab45.run()["standard"]["escaped"] == 0


def test_desk_minimisation_egress_pinned():
    r = _json("desk_min_results.json")
    assert r["released"]["conversations_with"] == {"FILE_NO": 120,
                                                   "NAME": 57}
    for k in ("minimal/0", "minimal/1"):
        assert r[k]["conversations_with"] == {"FILE_NO": 0, "NAME": 0}
    assert r["minimal/0"]["pass_guard"] + r["minimal/1"]["pass_guard"] \
        == 94
    assert r["bound/0"]["pass_guard"] + r["bound/1"]["pass_guard"] == 95


def test_vault_results_pinned():
    s = _json("vault_results.json")["summary"]
    assert s["reply/v2"]["leaked_values"] == 28
    assert s["extract/v2"]["fields_right"] == 111


def test_local_model_results_pinned():
    r = _json("detect_results.json")["heldout12/qwen3b"]
    lat = r["recorded_latency"]
    assert len(lat) == 12 and 240 < sum(lat) / 12 < 242
    n = _json("names_results.json")
    assert n["names/ner"]["found"] == 11
    assert n["names/qwen3b"]["found"] == 12
    assert n["words/qwen3b"]["canary_in_digits"] == 0
    assert n["words/grok"]["canary_in_digits"] == 10
