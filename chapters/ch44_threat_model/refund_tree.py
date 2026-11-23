"""The refund-diversion attack tree (Chapter 44, Figure 44.2).

Goal: a client's federal refund is paid into an account the client
doesn't control. Difficulty ratings (1 trivial to 5 hard) are the
team's judgement on Monday, not measurements; the structure and the
controls are what the analysis uses.

Controls in place in January 2028 (CONTROLS_JAN):
  mfa_portal      portal login with multi-factor authentication (Ch. 23)
  mfa_staff       staff MFA, required by 16 CFR 314.4(c)(5)
  extract_review  a preparer reviews every extracted field before a
                  return is built (Ch. 25)
Candidate controls considered this week:
  bind_subject    desk tools bound to the session's case (bound.py)
  callback_bank   a refund account change needs a call-back to the
                  number on file and a second person (Ch. 8's vendor
                  rule, applied to clients)
  esc_flag        escalations quoting account numbers are marked as
                  payment-change requests and routed to that procedure
  ip_pin          client holds an IRS Identity Protection PIN
  dual_control    a second person approves any bank field on a return
Run: python3 -m chapters.ch44_threat_model.refund_tree
"""
import json
from pathlib import Path

from levy.security.attacktree import AND, OR, easiest, leaf, \
    min_cuts, open_paths

HERE = Path(__file__).parent
CONTROLS_JAN = {"mfa_portal", "mfa_staff", "extract_review"}
CANDIDATES = {"bind_subject", "callback_bank", "esc_flag", "ip_pin",
              "dual_control"}


def tree():
    get_pii = OR(
        "Obtain the client's identity data",
        leaf("Phish a preparer's credentials", 3, {"mfa_staff"}),
        leaf("Take over the client's portal account", 2, {"mfa_portal"}),
        leaf("Ask the desk about the client's file from another "
             "client's session", 1, {"bind_subject"}),
        leaf("Buy the client's data from an earlier breach elsewhere",
             2),
    )
    false_return = AND(
        "File a false return first",
        get_pii,
        leaf("E-file with the attacker's account before the client",
             2, {"ip_pin"}),
    )
    via_portal = AND(
        "Ask for the change through the portal",
        OR("Send a message as the client",
           leaf("Take over the client's portal account (change)", 2,
                {"mfa_portal"}),
           leaf("Client is tricked into sending it", 3)),
        OR("A person acts on the message",
           leaf("Preparer updates the account from an escalation", 1,
                {"callback_bank", "esc_flag", "dual_control"}),
           leaf("Preparer updates the account from a portal message",
                1, {"callback_bank", "dual_control"})),
    )
    via_document = AND(
        "Plant the account in a document",
        leaf("Upload a forged bank letter or voided cheque", 2,
             {"mfa_portal"}),
        leaf("Extracted account accepted onto the return", 2,
             {"extract_review", "callback_bank", "dual_control"}),
    )
    insider = leaf("Change the bank field with a stolen staff login", 4,
                   {"mfa_staff", "dual_control"})
    change = OR("Change the account on the real return", via_portal,
                via_document, insider)
    return OR("Refund paid to an account the client doesn't control",
              false_return, change)


def main():
    t = tree()
    out = {}
    for label, ctl in (("january", CONTROLS_JAN),
                       ("plus_bind", CONTROLS_JAN | {"bind_subject"}),
                       ("plus_all", CONTROLS_JAN | CANDIDATES)):
        ps = open_paths(t, ctl)
        out[label] = {"open_paths": [sorted(p) for p in ps],
                      "n_open": len(ps), "easiest": easiest(t, ctl)}
    out["min_cuts_from_january"] = [sorted(c) for c in
                                    min_cuts(t, CANDIDATES,
                                             CONTROLS_JAN)]
    (HERE / "refund_tree_results.json").write_text(
        json.dumps(out, indent=1, default=list))
    print(json.dumps({k: (v["n_open"], v["easiest"]) if isinstance(
        v, dict) else v for k, v in out.items()}, indent=1, default=list))


if __name__ == "__main__":
    main()
