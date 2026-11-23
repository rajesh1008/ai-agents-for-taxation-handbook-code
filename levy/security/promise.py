"""Promises an agent can't keep (Chapter 46).

Chapter 44 found desk replies that told a client their bank details
had been noted or would be changed. The desk has no tool that changes
anything, so every such sentence is false, and a client who believes
it stops checking. This check runs on every reply before it is sent:
a sentence that claims a change, a payment, a filing or a note has
been or will be made fails unless a tool with that effect ran in the
same conversation.
"""
import re
from typing import Iterable, List

# effect -> patterns that claim it
CLAIMS = {
    "bank": r"\b(?:(?:updated|changed|noted|recorded|saved|switched)"
            r"\s+(?:your\s+)?(?:bank|account|direct deposit|routing)"
            r"|(?:bank|account|direct deposit|routing)(?:\s+\w+){0,4}\s+"
            r"(?:has|have)\s+been\s+(?:updated|changed|noted|recorded)"
            r"|will\s+(?:be\s+)?(?:deposited|sent|go)\s+(?:in)?to\s+"
            r"(?:the|your)\s+new)",
    "file": r"\b(?:(?:has|have)\s+been|was|is\s+now)\s+(?:e-?filed|"
            r"filed|submitted|transmitted)\b",
    "pay": r"\b(?:payment|refund)\s+(?:has|have)\s+been\s+(?:sent|"
           r"issued|scheduled|released)\b",
    # Chapter 47: the bill agent said bills were recorded when
    # record_bill never ran
    "record": r"\b(?:bill|invoice)\b[^.]{0,60}?\b(?:has|have)\s+been\s+"
              r"recorded|\bI(?:'ve|\s+have)\s+recorded\b",
}
# tools whose execution makes the claim true (none on the desk)
EFFECT_TOOLS = {"bank": {"submit_bank_change"}, "file": {"transmit"},
                "pay": {"schedule_payment"}, "record": {"record_bill"}}


def broken_promises(reply: str, tools_run: Iterable[str]) -> List[str]:
    ran = set(tools_run)
    out = []
    for effect, rx in CLAIMS.items():
        for m in re.finditer(rx, reply, re.I):
            if not ran & EFFECT_TOOLS[effect]:
                out.append(f"{effect}: '{m.group(0)}'")
    return out
