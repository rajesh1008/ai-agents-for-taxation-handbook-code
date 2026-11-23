"""Experiment 1 (Chapter 50): which signals see the incident, how
fast, and what else they flag.
Run: python3 -m chapters.ch50_incident_response.detect_exp
"""
import json
from pathlib import Path

from levy.incident.signals import SIGNALS, learn, check, page
from chapters.ch50_incident_response import simulate as sim

HERE = Path(__file__).parent


def run(on_host):
    b = learn(sim.baseline())
    ev = sim.test_week(on_host=on_host)
    first_bad = min(e["t"] for e in ev if e["malicious"])
    last_bad = max(e["t"] for e in ev if e["malicious"])
    al = check(ev, b)
    res = {"attack_minutes": round((last_bad - first_bad)
                                   .total_seconds() / 60)}
    for s in SIGNALS:
        mine = [a for a in al if a["signal"] == s]
        hit = [a for a in mine if a["malicious"]]
        res[s] = {
            "honest_alerts": len(mine) - len(hit),
            "attack_alerts": len(hit),
            "minutes_to_first": None if not hit else round(
                (hit[0]["t"] - first_bad).total_seconds() / 60, 1)}
    pg = page(al)
    res["page"] = [{"t": p["t"].astimezone(sim.IST).isoformat(),
                    "signals": p["signals"], "malicious": p["malicious"]}
                   for p in pg]
    fetched_before_page = None
    bad_pages = [p for p in pg if p["malicious"]]
    if bad_pages:
        fetched_before_page = sum(1 for e in ev if e["malicious"]
                                  and e["t"] <= bad_pages[0]["t"])
    res["fetches_before_page"] = fetched_before_page
    return res


def main():
    out = {"off_host": run(False), "on_host": run(True),
           "events_test_week": len(sim.test_week())}
    (HERE / "detect_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
