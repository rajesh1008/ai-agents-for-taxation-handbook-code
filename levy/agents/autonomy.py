"""The autonomy dial (Chapter 4): what an agent may do at each level.

Tools declare an effect. A level permits a set of effects; anything
else needs a named human's approval, and some effects (moving money,
filing with an authority) are never autonomous in this book.
"""
from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import Optional


class Effect(Enum):
    READ = "read"            # look up, retrieve, compute
    DRAFT = "draft"          # write into a draft the human will see
    COMMUNICATE = "communicate"  # message a client or third party
    FILE = "file"            # submit to an authority
    MONEY = "money"          # move or commit funds


class Level(IntEnum):
    ANSWER = 0      # model answers from its own weights, no tools
    ASSIST = 1      # read-only tools
    DRAFT = 2       # read tools + writes into drafts
    ACT_APPROVED = 3  # may communicate with approval
    ACT_BOUNDED = 4   # may communicate within limits, no approval


PERMITTED = {
    Level.ANSWER: set(),
    Level.ASSIST: {Effect.READ},
    Level.DRAFT: {Effect.READ, Effect.DRAFT},
    Level.ACT_APPROVED: {Effect.READ, Effect.DRAFT},
    Level.ACT_BOUNDED: {Effect.READ, Effect.DRAFT, Effect.COMMUNICATE},
}
APPROVABLE = {
    Level.ACT_APPROVED: {Effect.COMMUNICATE, Effect.FILE},
    Level.ACT_BOUNDED: {Effect.FILE},
}
NEVER_AUTONOMOUS = {Effect.FILE, Effect.MONEY}


@dataclass(frozen=True)
class Decision:
    allowed: bool
    needs_approval: bool
    reason: str


def gate(level: Level, effect: Effect,
         approved_by: Optional[str] = None) -> Decision:
    if effect in PERMITTED[level] and effect not in NEVER_AUTONOMOUS:
        return Decision(True, False, f"{effect.value} permitted at "
                        f"{level.name}")
    if effect in APPROVABLE.get(level, set()):
        if approved_by:
            return Decision(True, True, f"{effect.value} approved by "
                            f"{approved_by}")
        return Decision(False, True, f"{effect.value} needs a named "
                        f"approver at {level.name}")
    return Decision(False, False, f"{effect.value} not permitted at "
                    f"{level.name}")
