"""Client channels: what may travel where.

The portal carries documents and facts behind the client's login. Email and
text carry nudges and links, never identifiers. Voice needs a call-back to the
number on file before any fact is discussed, and the agent never reads an
identifier aloud. Every channel's summary lands in the portal record.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Dict, List

from levy.tools.redact import redact


@dataclass(frozen=True)
class Rule:
    documents_in: bool
    facts_out: bool                 # may carry the client's tax facts to the client
    identifiers_out: bool
    identity: str                   # what proves who we are talking to


RULES: Dict[str, Rule] = {
    "portal": Rule(True, True, False, "portal login with multi-factor authentication"),
    "email": Rule(False, False, False, "none: email is a nudge and a link"),
    "sms": Rule(False, False, False, "none: reminders only"),
    "chat": Rule(True, True, False, "portal chat inside the logged-in session"),
    "voice": Rule(False, True, False, "call-back to the number on file, then a shared detail"),
}


def outbound(channel: str, text: str, identity_verified: bool = False) -> Dict[str, object]:
    """Decide whether a message may go out on a channel, and in what form."""
    r = RULES[channel]
    problems: List[str] = []
    red_text, counts = redact(text)
    if counts and not r.identifiers_out:
        problems.append("identifiers removed: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    else:
        red_text = text if r.identifiers_out else red_text
    if not r.facts_out and re.search(r"\$\s?\d|\b\d{1,3}(?:,\d{3})+\b", red_text):
        problems.append(f"amounts may not travel by {channel}: send a portal link instead")
        return {"send": False, "text": None, "problems": problems}
    if channel == "voice" and not identity_verified:
        problems.append("identity not verified: call back on the number on file first")
        return {"send": False, "text": None, "problems": problems}
    return {"send": True, "text": red_text, "problems": problems, "facts_allowed": r.facts_out}
