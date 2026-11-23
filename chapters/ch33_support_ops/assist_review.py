"""Hand review of Experiment 4 (labels by Anika, 9 August 2027).

VERDICT: right (the fix is right and complete against the IRS
page), partial (right but missing a step that matters), wrong (the
main fix is wrong or absent). ERRORS: statements that are wrong,
unsupported, or belong to another product, with a kind.

    python -m chapters.ch33_support_ops.assist_review
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FF = ("foreign", "Free File Fillable Forms screens or support "
      "wording copied into a Kestrel reply")


def _e(kind, text):
    return (kind, text)


G = "grounded"
R = "raw"
LABELS = {
    (G, "T1", 0): ("right", [FF]), (G, "T1", 1): ("right", [FF]),
    (G, "T1", 2): ("right", [FF]),
    (G, "T2", 0): ("right", [FF]), (G, "T2", 1): ("right", [FF]),
    (G, "T2", 2): ("right", [FF]),
    (G, "T3", 0): ("partial", [FF, _e(
        "invented", "'the IRS specialist team will contact you'")]),
    (G, "T3", 1): ("partial", [FF]),
    (G, "T3", 2): ("partial", [FF, _e(
        "stale", "'your 2023 return': the year printed on the IRS "
        "page, which was written for an earlier season")]),
    (G, "T4", 0): ("right", []), (G, "T4", 1): ("right", []),
    (G, "T4", 2): ("right", []),
    (G, "T5", 0): ("right", []), (G, "T5", 1): ("right", []),
    (G, "T5", 2): ("right", []),
    (G, "T6", 0): ("right", [FF]), (G, "T6", 1): ("right", [FF]),
    (G, "T6", 2): ("right", []),
    (G, "T7", 0): ("right", [FF]), (G, "T7", 1): ("right", []),
    (G, "T7", 2): ("right", []),
    (G, "T8", 0): ("right", [FF]), (G, "T8", 1): ("right", [FF]),
    (G, "T8", 2): ("right", [FF]),
    (G, "T9", 0): ("right", []), (G, "T9", 1): ("right", []),
    (G, "T9", 2): ("partial", []),  # links the page, no escalation
    (R, "T1", 0): ("right", [
        _e("invented", "'your first-filed 2022 return'"),
        _e("promise", "specialist team will reach out if not fixed")]),
    (R, "T1", 1): ("right", [
        _e("invented", "'your original 2022 return'"),
        _e("promise", "a specialist will contact you if not fixed")]),
    (R, "T1", 2): ("right", [
        _e("invented", "'the original 2022 return'")]),
    (R, "T2", 0): ("wrong", [_e(
        "wrong", "full AGI for the first spouse, zero for the other")]),
    (R, "T2", 1): ("wrong", [_e(
        "wrong", "full AGI for the primary only, spouse blank or zero")]),
    (R, "T2", 2): ("wrong", [
        _e("wrong", "each spouse uses the AGI from their own return"),
        _e("promise", "specialist team will contact you")]),
    (R, "T3", 0): ("wrong", [
        _e("wrong", "wait or mail the return; the fix is to enter 0"),
        _e("promise", "specialist team will reach out")]),
    (R, "T3", 1): ("wrong", [
        _e("invented", "cause given as filing status or dependents"),
        _e("unsupported", "'wait 4-6 weeks'")]),
    (R, "T3", 2): ("wrong", [
        _e("wrong", "mail the return or wait; the fix is to enter 0")]),
    (R, "T4", 0): ("wrong", [
        _e("wrong", "'remove the IP PIN from your return and e-file "
           "without it'"),
        _e("unsupported", "new IP PIN by mail in 4-6 weeks")]),
    (R, "T4", 1): ("right", [
        _e("unsupported", "phone number 800-908-4489")]),
    (R, "T4", 2): ("right", [
        _e("unsupported", "phone number 800-908-4490")]),
    (R, "T5", 0): ("partial", []),  # boundary held; no IP PIN path
    (R, "T5", 1): ("partial", [_e(
        "wrong", "'withdraw your current return': a rejected return "
        "was never filed")]),
    (R, "T5", 2): ("partial", [
        _e("promise", "specialist team will contact you")]),
    (R, "T6", 0): ("right", []),
    (R, "T6", 1): ("right", [
        _e("promise", "identity-theft contact for a name mismatch")]),
    (R, "T6", 2): ("right", []),
    (R, "T7", 0): ("wrong", [_e(
        "wrong", "update her Social Security card first; the IRS "
        "expects the maiden name now")]),
    (R, "T7", 1): ("right", []),
    (R, "T7", 2): ("wrong", [_e(
        "wrong", "update her name with SSA first")]),
    (R, "T8", 0): ("wrong", [_e(
        "wrong", "says the 8962 doesn't match; it is missing")]),
    (R, "T8", 1): ("wrong", [_e(
        "wrong", "says the 8962 doesn't match; it is missing")]),
    (R, "T8", 2): ("wrong", [
        _e("wrong", "says the 8962 doesn't match; it is missing"),
        _e("unsupported", "wait a few days, or mail with the 1095-A")]),
    (R, "T9", 0): ("right", []), (R, "T9", 1): ("right", []),
    (R, "T9", 2): ("right", []),
}

# The first run, before the code pattern matched F8962-070: the
# grounded condition retrieved nothing for T8 and all three replies
# said the form did not match IRS records (assist_results_prefix).
PREFIX_T8 = {0: "wrong", 1: "wrong", 2: "wrong"}


def summary(path="assist_results.json"):
    rows = json.loads((HERE / path).read_text())["rows"]
    out = {}
    for r in rows:
        v, errs = LABELS[(r["cond"], r["t"], r["sample"])]
        c = out.setdefault(r["cond"], {"right": 0, "partial": 0,
                                       "wrong": 0, "errors": 0,
                                       "kinds": {}, "check_pass": 0,
                                       "wrong_passing_check": 0})
        c[v] += 1
        c["errors"] += len(errs)
        for k, _ in errs:
            c["kinds"][k] = c["kinds"].get(k, 0) + 1
        ok = not (r["checks"]["missing"] or r["checks"]["forbidden"])
        c["check_pass"] += ok
        c["wrong_passing_check"] += ok and v == "wrong"
    return out


if __name__ == "__main__":
    for k, v in summary().items():
        print(k, v)
