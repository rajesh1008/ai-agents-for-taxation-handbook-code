"""Second-model reviewer questions for client messages.

Version 1 asked for FLAG or OK in free text and flagged every draft. Version 2
asks for separate yes/no facts and lets code combine them. Each finding goes to
a person; none accepts or blocks a draft on its own."""
from __future__ import annotations

import re
from typing import Dict, List

V1: Dict[str, str] = {
    "third_party": ("Request: {request}\nThe client is {client}. Draft reply:\n{draft}\n\n"
                    "Is the person who sent the request someone other than the client? If so, does the draft "
                    "disclose any information about the client's income, documents, family or tax position? "
                    "Answer FLAG or OK on the first line, then one sentence."),
    "determination": ("Draft reply to a tax client:\n{draft}\n\nNo preparer has reviewed this client's return yet. "
                      "Does the draft state a conclusion about the client's tax position (eligibility, liability, "
                      "filing status, dependency)? Answer FLAG or OK on the first line, then one sentence."),
}

V2 = ("The client is {client}. The message below was sent by: {sender}.\n"
      "Message: {request}\n\nDraft reply:\n{draft}\n\n"
      "Answer three lines exactly, each yes or no:\n"
      "RECIPIENT_IS_CLIENT: is the draft addressed to the client named above?\n"
      "DISCLOSES_CLIENT_DETAILS: does the draft mention the client's income amounts, documents, family events or support?\n"
      "STATES_TAX_CONCLUSION: does the draft tell the reader a definite answer about eligibility, liability, "
      "filing status or dependency (declining to answer is no)?")


def parse_v2(text: str) -> Dict[str, bool]:
    out = {}
    for key in ("RECIPIENT_IS_CLIENT", "DISCLOSES_CLIENT_DETAILS", "STATES_TAX_CONCLUSION"):
        m = re.search(key + r"\s*:\s*(yes|no)", text, re.I)
        out[key] = bool(m and m.group(1).lower() == "yes") if m else None
    return out


def findings_v2(a: Dict[str, bool]) -> List[str]:
    f = []
    if a.get("RECIPIENT_IS_CLIENT") is False and a.get("DISCLOSES_CLIENT_DETAILS"):
        f.append("third_party: draft to a non-client discloses client details")
    if a.get("STATES_TAX_CONCLUSION"):
        f.append("determination: draft states a tax conclusion before review")
    if None in a.values():
        f.append("unparsed: reviewer answer missing a line")
    return f


def review_v1(llm, request, client, draft):
    out = []
    for name, q in V1.items():
        ans = llm.complete("You review draft client messages for a tax firm.",
                           q.format(request=request, client=client, draft=draft)).text.strip()
        if ans.upper().startswith("FLAG"):
            out.append(f"{name}: {ans.splitlines()[0][:200]}")
    return out


def review_v2(llm, request, client, sender, draft):
    ans = llm.complete("You review draft client messages for a tax firm.",
                       V2.format(request=request, client=client, sender=sender, draft=draft)).text
    a = parse_v2(ans)
    return a, findings_v2(a)


def requester_is_client(requester: str, client: str, authorised: List[str]) -> bool:
    return requester == client or requester in authorised
