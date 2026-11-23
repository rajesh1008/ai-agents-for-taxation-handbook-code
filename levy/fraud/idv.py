"""Which identity checks an impostor can pass (Chapter 49).

Each check is defeated by a set of attacker capabilities; an attacker
profile is a set of capabilities. defeats(profile, check) is true if
the profile holds everything the check needs. A policy is a list of
checks that must all pass, so it is defeated only if every check is.

The capabilities follow the patterns in IRS warnings and in this
book's earlier chapters: breached identity data, prior-year return
data from a stolen copy, a taken-over mailbox, a hijacked phone
number, a taken-over IRS online account, forged documents, and a
person who is physically present with real documents.

These are modelling assumptions, written down so they can be argued
with: for instance, that a password reset by email plus a code to the
phone opens the client portal, and that a taken-over mailbox holds
enough past correspondence to answer questions about the engagement.
The IP PIN is not a check here: it protects the client at the IRS
against a return filed elsewhere, and does nothing about who is
asking the firm for a change.
"""
from typing import Dict, FrozenSet, List

CAPS = ("pii", "prior_return", "email", "phone", "irs_account",
        "forged_docs", "in_person")
CHECKS: Dict[str, List[FrozenSet[str]]] = {
    # each entry: alternative capability sets that defeat the check
    "kba_identity": [frozenset({"pii"})],
    "kba_prior_agi": [frozenset({"pii", "prior_return"})],
    "email_link": [frozenset({"email"})],
    "sms_code": [frozenset({"phone"})],
    "callback_on_file": [frozenset({"phone"})],
    "engagement_history": [frozenset({"email"}),
                           frozenset({"in_person"})],
    "photo_id_video": [frozenset({"forged_docs"}),
                       frozenset({"in_person"})],
    "portal_mfa": [frozenset({"email", "phone"})],
}
PROFILES = {
    "breach_data": {"pii"},
    "breach_plus_return": {"pii", "prior_return"},
    "mailbox_takeover": {"pii", "prior_return", "email"},
    "mailbox_and_phone": {"pii", "prior_return", "email", "phone"},
    "irs_account_takeover": {"pii", "prior_return", "irs_account"},
    "household_member": {"pii", "prior_return", "in_person"},
}
POLICIES = {
    "email_only": ["email_link"],
    "kba": ["kba_identity", "kba_prior_agi"],
    "sms": ["sms_code"],
    "callback": ["callback_on_file"],
    "callback_history": ["callback_on_file", "engagement_history"],
    "callback_history_video": ["callback_on_file",
                               "engagement_history", "photo_id_video"],
}


def defeats(profile, check) -> bool:
    return any(need <= set(profile) for need in CHECKS[check])


def policy_defeated(profile, policy) -> bool:
    return all(defeats(profile, c) for c in POLICIES[policy])


def matrix():
    return {p: {pol: policy_defeated(caps, pol) for pol in POLICIES}
            for p, caps in PROFILES.items()}
