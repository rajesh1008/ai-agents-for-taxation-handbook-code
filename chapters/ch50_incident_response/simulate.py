"""A synthetic fortnight of gateway audit events, with one incident
(Chapter 50). Everything is invented: clients, hosts and the attack.

Ashgrove has 4,950 clients. The Pune bookkeeping queue holds 1,180 of
them, and the bookkeeping agent's token (principal `bk_agent`) is
scoped to that queue, as Chapter 46 set up. Baseline: 13 to 26
February 2028. Test week: 27 February to 4 March 2028.

The incident: the agent's token, copied from a Pune machine, is used
from an outside host on Saturday 4 March from 01:12 IST, fetching
documents for 412 clients of the queue in under three hours. The
`on_host` variant runs the same fetches from the agent's own host,
as an attacker with remote control of that machine would.

The test week also has three honest oddities, designed in so the
signals have something to get wrong: a replacement queue host from
Wednesday 1 March, one late-evening close run on Tuesday 29 February
and a month-start burst on 1 March.
"""
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
ET = ZoneInfo("America/Indiana/Indianapolis")
N_FIRM, N_QUEUE, N_STOLEN = 4950, 1180, 412
RES = [("US-IN", .52), ("US-TX", .09), ("US-CO", .06), ("US-FL", .07),
       ("US-WA", .04), ("US-CA", .08), ("US-other", .09), ("EU", .03),
       ("IND", .02)]
DOCS = [("w2", ("name", "ssn", "address")),
        ("1099", ("name", "ssn", "address")),
        ("bank_stmt", ("name", "account", "address")),
        ("invoice", ("name", "address")),
        ("engagement", ("name", "address", "email")),
        ("receipt", ("name",))]
DOC_W = [.18, .12, .15, .25, .15, .15]
TOOLS_BK = ["ledger.read", "docs.fetch", "bills.list"]


def clients(seed=50):
    r = random.Random(seed)
    names = [k for k, _ in RES]
    w = [p for _, p in RES]
    out = []
    for i in range(N_FIRM):
        out.append({"id": f"C{i:04d}", "res": r.choices(names, w)[0],
                    "queue": i < N_QUEUE})
    return out


def _ev(t, principal, host, tool, client, doc=None, malicious=False):
    lt = t.astimezone(IST if principal == "bk_agent" else ET)
    return {"t": t, "local_hour": lt.hour, "principal": principal,
            "host": host, "tool": tool, "client": client, "doc": doc,
            "malicious": malicious}


def _day_events(r, day, cs, queue, host_bk="pune-q1", burst=1.0,
                late=False):
    ev = []
    if day.weekday() < 5:
        hours = list(range(9, 19)) + ([21, 22] if late else [])
        for h in hours:
            k = int(r.randint(18, 32) * (burst if h in (10, 11) else 1))
            for c in r.sample(queue, k):
                t = datetime(day.year, day.month, day.day, h,
                             r.randint(0, 59), tzinfo=IST)
                tool = r.choice(TOOLS_BK)
                doc = r.choices([d for d, _ in DOCS], DOC_W)[0] \
                    if tool == "docs.fetch" else None
                ev.append(_ev(t, "bk_agent", host_bk, tool, c["id"], doc))
        for h in range(8, 18):
            for c in r.sample(cs, r.randint(6, 14)):
                t = datetime(day.year, day.month, day.day, h,
                             r.randint(0, 59), tzinfo=ET)
                tool = r.choice(["portal.reply", "rules.compute",
                                 "docs.fetch"])
                ev.append(_ev(t, "prep_assistant", "fw-app1", tool,
                              c["id"], "w2" if tool == "docs.fetch"
                              else None))
    return ev


def baseline(seed=50):
    r = random.Random(seed + 1)
    cs = clients(seed)
    q = [c for c in cs if c["queue"]]
    ev = []
    d = datetime(2028, 2, 13)
    for k in range(14):
        ev += _day_events(r, d + timedelta(days=k), cs, q)
    return ev


def attack(seed=50, host="vps-203-0-113-7"):
    r = random.Random(seed + 3)
    q = [c for c in clients(seed) if c["queue"]]
    victims = r.sample(q, N_STOLEN)
    t = datetime(2028, 3, 4, 1, 12, tzinfo=IST)
    ev = []
    for c in victims:
        t += timedelta(seconds=r.randint(10, 40))
        doc = r.choices([d for d, _ in DOCS], DOC_W)[0]
        ev.append(_ev(t, "bk_agent", host, "docs.fetch", c["id"], doc,
                      malicious=True))
    return ev


def test_week(seed=50, on_host=False):
    r = random.Random(seed + 2)
    cs = clients(seed)
    q = [c for c in cs if c["queue"]]
    ev = []
    d = datetime(2028, 2, 27)
    for k in range(7):
        day = d + timedelta(days=k)
        host = "pune-q2" if day >= datetime(2028, 3, 1) else "pune-q1"
        ev += _day_events(r, day, cs, q, host_bk=host,
                          burst=1.6 if day.day == 1 else 1.0,
                          late=(day.day == 29))
    ev += attack(seed, host="pune-q2" if on_host else "vps-203-0-113-7")
    return sorted(ev, key=lambda e: e["t"])


def fields(doc):
    return dict(DOCS)[doc] if doc else ()
