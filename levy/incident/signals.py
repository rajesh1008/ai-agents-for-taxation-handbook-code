"""Detection signals over gateway audit events (Chapter 50).

An event is one tool call through the gateway: time, principal (the
token's owner), source host, tool and client. Each signal compares a
window of events with the principal's own baseline, learned from a
clean period. Signals are named so an alert says why it fired.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from typing import Dict, List, Set


@dataclass
class Baseline:
    hosts: Dict[str, Set[str]]
    tools: Dict[str, Set[str]]
    hours: Dict[str, Set[int]]          # local hours seen
    clients_per_hour_max: Dict[str, int]


def learn(events) -> Baseline:
    hosts, tools, hours = defaultdict(set), defaultdict(set), \
        defaultdict(set)
    per_hour = defaultdict(lambda: defaultdict(set))
    for e in events:
        p = e["principal"]
        hosts[p].add(e["host"])
        tools[p].add(e["tool"])
        hours[p].add(e["local_hour"])
        per_hour[p][e["t"].replace(minute=0, second=0)].add(e["client"])
    cmax = {p: max(len(s) for s in hs.values()) for p, hs in
            per_hour.items()}
    return Baseline(dict(hosts), dict(tools), dict(hours), cmax)


SIGNALS = ("new_host", "new_tool", "unusual_hour", "breadth")


def check(events, b: Baseline, factor: float = 2.0) -> List[dict]:
    """Alerts in time order: {t, principal, signal, detail}."""
    alerts, seen = [], set()
    window = defaultdict(list)
    for e in sorted(events, key=lambda x: x["t"]):
        p = e["principal"]
        found = []
        if e["host"] not in b.hosts.get(p, set()):
            found.append(("new_host", e["host"]))
        if e["tool"] not in b.tools.get(p, set()):
            found.append(("new_tool", e["tool"]))
        if e["local_hour"] not in b.hours.get(p, set()):
            found.append(("unusual_hour", e["local_hour"]))
        w = window[p]
        w.append(e)
        cut = e["t"] - timedelta(hours=1)
        while w and w[0]["t"] < cut:
            w.pop(0)
        n = len({x["client"] for x in w})
        if n > factor * b.clients_per_hour_max.get(p, 0):
            found.append(("breadth", n))
        for sig, det in found:
            key = (p, sig, str(det) if sig != "breadth" else "")
            if key in seen:
                continue
            seen.add(key)
            alerts.append({"t": e["t"], "principal": p, "signal": sig,
                           "detail": det,
                           "malicious": bool(e.get("malicious"))})
    return alerts


def page(alerts, within=timedelta(hours=1), need=2):
    """Times to wake someone: `need` different signals for one
    principal inside `within`. Everything else waits for the day."""
    out, done = [], set()
    for a in alerts:
        near = {b["signal"] for b in alerts
                if b["principal"] == a["principal"]
                and a["t"] - within <= b["t"] <= a["t"]}
        key = (a["principal"], a["t"].date())
        if len(near) >= need and key not in done:
            done.add(key)
            out.append({**a, "signals": sorted(near)})
    return out
