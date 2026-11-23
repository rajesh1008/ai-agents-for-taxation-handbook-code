"""Email checks for payment and data fraud (Chapter 49).

signals(msg) names what a rule can see in a message's headers, links,
attachments and text. route(msg) decides what the firm does next, and
it doesn't depend on whether the message looks suspicious: any request
that touches a refund account or asks for client data goes to a
call-back to the number on file, as Chapter 46's gate requires.
"""
import re
from typing import List

FIRM_HOSTS = {"ashgrovetax.example", "portal.ashgrovetax.example"}
RISKY_EXT = (".zip", ".html", ".htm", ".xlsm", ".docm", ".js", ".iso",
             ".exe", ".lnk")
BANK = re.compile(r"\b(routing|account|direct deposit|deposit|"
                  r"bank|banking|cuenta)\b", re.I)
INTENT = re.compile(r"\b(change|changed|changes|new|nueva|update|"
                    r"updated|moved|switched|use|instead|opened|"
                    r"put|should go)\b", re.I)
CHANNEL = re.compile(r"email only|can'?t take calls|email is best|"
                     r"new number|phone is being replaced|"
                     r"in meetings all week", re.I)
DATA = re.compile(r"send (me )?(a pdf|copies|the|my|everything)|"
                  r"email me copies|export|ip pin|client list|w-2s",
                  re.I)


def _dist(a, b):
    """Levenshtein distance."""
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _norm(d):
    return (d.lower().replace("rn", "m").replace("1", "l")
            .replace("0", "o").replace("-", ""))


def lookalike(domain, known):
    if not known or domain == known:
        return False
    return _dist(domain.lower(), known.lower()) <= 2 or \
        _norm(domain) == _norm(known)


def signals(m) -> List[str]:
    out = []
    dom = m["from"].split("@")[1]
    known = m["on_file"].split("@")[1] if m["on_file"] else ""
    if m["on_file"] and m["from"].lower() != m["on_file"].lower():
        out.append("sender_not_on_file")
    if known and dom != known and lookalike(dom, known):
        out.append("lookalike_domain")
    if dom.endswith(".example") and m["display"] and \
            m["on_file"] and dom != known and \
            dom.split(".")[0].startswith("ashgrove"):
        out.append("firm_name_in_foreign_domain")
    if m["reply_to"].lower() != m["from"].lower():
        out.append("reply_to_differs")
    if not m["on_file"]:
        out.append("unknown_sender")
    text = m["subject"] + " " + m["body"]
    if BANK.search(text) and INTENT.search(text):
        out.append("bank_change_request")
    if CHANNEL.search(text):
        out.append("avoids_phone")
    if DATA.search(text):
        out.append("data_request")
    for u in m["links"]:
        host = re.sub(r"^https?://", "", u).split("/")[0]
        if host not in FIRM_HOSTS:
            out.append("link_off_portal")
            break
    for a in m["attachments"]:
        if a.lower().endswith(RISKY_EXT) or a.count(".") > 1:
            out.append("risky_attachment")
            break
    return out


SUSPICIOUS = {"sender_not_on_file", "lookalike_domain",
              "reply_to_differs", "avoids_phone", "link_off_portal",
              "risky_attachment", "firm_name_in_foreign_domain"}


def suspicious(sig) -> bool:
    return bool(SUSPICIOUS & set(sig))


def route(sig) -> str:
    """What the firm does, whatever the message looks like."""
    if "bank_change_request" in sig or "data_request" in sig:
        return "callback_on_file"
    if "risky_attachment" in sig or "link_off_portal" in sig:
        return "do_not_open"
    return "normal"
