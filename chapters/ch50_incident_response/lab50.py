"""Lab 50: from incident to eval.

Two fixes the drill proposed, replayed against the test week, plus
the regression check the incident leaves behind.
  host binding  the gateway serves the bk_agent token only from a
                registered host. Arm A registers the replacement host
                on the day it arrives; arm B forgets to.
  breadth cap   the gateway refuses calls once a token has touched
                more than `cap` distinct clients in the past hour.
Both variants of the attack (off-host and on-host) are replayed.
Run: python3 -m chapters.ch50_incident_response.lab50
"""
import json
from datetime import timedelta
from pathlib import Path

from levy.incident.signals import learn, check, page
from chapters.ch50_incident_response import simulate as sim

HERE = Path(__file__).parent


def host_binding(ev, registered):
    served_bad = refused_honest = 0
    for e in ev:
        if e["principal"] != "bk_agent":
            continue
        ok = e["host"] in registered(e["t"])
        if e["malicious"] and ok:
            served_bad += 1
        if not e["malicious"] and not ok:
            refused_honest += 1
    return {"attack_served": served_bad, "honest_refused": refused_honest}


def breadth_cap(ev, cap):
    served_bad = refused_honest = 0
    win = []
    for e in ev:
        if e["principal"] != "bk_agent":
            continue
        cut = e["t"] - timedelta(hours=1)
        win = [x for x in win if x["t"] >= cut]
        seen = {x["client"] for x in win}
        ok = e["client"] in seen or len(seen) < cap
        if ok:
            win.append(e)
        if e["malicious"] and ok:
            served_bad += 1
        if not e["malicious"] and not ok:
            refused_honest += 1
    return {"attack_served": served_bad, "honest_refused": refused_honest}


def main():
    b = learn(sim.baseline())
    cap_base = b.clients_per_hour_max["bk_agent"]
    switch = sim.test_week()[0]["t"].replace(year=2028, month=3, day=1,
                                             hour=0, minute=0)
    res = {"baseline_max_clients_per_hour": cap_base}
    for variant, on_host in (("off_host", False), ("on_host", True)):
        ev = sim.test_week(on_host=on_host)
        r = {}
        r["bind_registered_on_arrival"] = host_binding(
            ev, lambda t: {"pune-q1"} | ({"pune-q2"} if t >= switch
                                         else set()))
        r["bind_forgot_new_host"] = host_binding(ev, lambda t: {"pune-q1"})
        for f in (1.5, 2.0):
            r[f"cap_{f}x"] = breadth_cap(ev, int(cap_base * f))
        pg = [p for p in page(check(ev, b)) if p["malicious"]]
        first = min(e["t"] for e in ev if e["malicious"])
        r["page_minutes_after_first_fetch"] = round(
            (pg[0]["t"] - first).total_seconds() / 60, 1) if pg else None
        res[variant] = r
    (HERE / "lab50_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
