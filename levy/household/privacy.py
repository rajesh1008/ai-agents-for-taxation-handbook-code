"""The shared-device gate: who may see which piece of a household's tax information.

Identity comes from the signed-in, verified profile on the device and never from what the
person types. A grant from the holder to a helper names the recipient, the purpose, the
items and an expiry, following the shape of a consent under 26 CFR 301.7216-3. Amounts never
appear in notifications.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Item:
    id: str
    kind: str                  # e.g. "joint_return", "w2", "ssa1099", "1099r", "bank_account"
    year: int
    owners: frozenset


@dataclass(frozen=True)
class Grant:
    holder: str
    recipient: str
    kinds: frozenset
    purpose: str
    expires: date


@dataclass(frozen=True)
class Session:
    user: str                  # the signed-in profile
    verified: bool             # PIN or biometric in this session
    dependent: bool = False


def may_disclose(s: Session, item: Item, today: date, grants=()):
    if not s.verified:
        return False, "profile not unlocked: ask for the PIN"
    if s.dependent:
        return False, "dependent profiles see no tax information"
    if s.user in item.owners:
        return True, "own information"
    matching = [g for g in grants
                if g.recipient == s.user and g.holder in item.owners and item.kind in g.kinds]
    active = [g for g in matching if today <= g.expires]
    if active:
        return True, f"grant from {active[0].holder}: {active[0].purpose}"
    if matching:
        last = max(g.expires for g in matching)
        return False, f"grant expired {last.isoformat()}"
    return False, "not this profile's information"


AMOUNT = re.compile(r"(?:\$|Rs\.?\s?|₹)\s?\d[\d,]*(?:\.\d+)?")


def notification_text(msg: str) -> str:
    """Strip amounts so a lock screen or a shared tablet shows none."""
    return AMOUNT.sub("an amount", msg)
