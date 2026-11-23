"""Experiment 2 (Chapter 50): what the logs let the firm say about
who was affected, and which notices each answer triggers.

Four logging levels, applied to the same incident:
  L0  no gateway log: every client of the firm is presumed affected
  L1  token-level log (principal, host, counts): every client the
      token could reach, the 1,180 in the Pune queue
  L2  one row per call with the client: the 412 fetched
  L3  L2 plus the document type: the firm knows which fetches
      returned an SSN or account number
State laws count "personal information" (name plus SSN, account
number and similar); the FTC counts customer information, which
includes the fact of being a client, so at every level the FTC count
is everyone presumed reached. EU and Indian residents count if any of
their personal data was reached.
Discovery for the drill: Friday 3 March 2028, 14:50 Eastern, eight
minutes after the page.
Run: python3 -m chapters.ch50_incident_response.scope_exp
"""
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from levy.incident.clocks import Incident, obligations, earliest
from chapters.ch50_incident_response import simulate as sim

HERE = Path(__file__).parent
DISCOVERED = datetime(2028, 3, 3, 14, 50, tzinfo=sim.ET)
SENSITIVE = {"ssn", "account"}


def reached(level):
    cs = {c["id"]: c for c in sim.clients()}
    att = sim.attack()
    if level == "L0":
        return list(cs.values()), None
    if level == "L1":
        return [c for c in cs.values() if c["queue"]], None
    fetched = {e["client"]: e["doc"] for e in att}
    rows = [cs[k] for k in fetched]
    if level == "L2":
        return rows, None
    return rows, {k: bool(SENSITIVE & set(sim.fields(d)))
                  for k, d in fetched.items()}


def incident_for(level):
    rows, sens = reached(level)
    pi = Counter(c["res"] for c in rows
                 if sens is None or sens[c["id"]])
    anyd = Counter(c["res"] for c in rows)
    residents = {k: v for k, v in pi.items()
                 if k.startswith("US-") and k != "US-other"}
    residents["US-other"] = pi.get("US-other", 0)
    for k in ("EU", "IND"):
        if anyd.get(k):
            residents[k] = anyd[k]
    us_any = sum(v for k, v in anyd.items() if k.startswith("US-"))
    eu_high = sens is None or any(
        sens[c["id"]] for c in rows if c["res"] == "EU")
    return Incident(DISCOVERED, residents, ftc_consumers=us_any,
                    eu_high_risk=eu_high), len(rows), \
        sum(pi.values())


def main():
    out = {}
    for lv in ("L0", "L1", "L2", "L3"):
        inc, n, n_pi = incident_for(lv)
        obs = earliest(obligations(inc))
        out[lv] = {
            "clients_presumed": n, "with_sensitive_data": n_pi,
            "ftc_count": inc.ftc_consumers,
            "residents": inc.residents,
            "notices": len(obs),
            "residents_to_notify": sum(
                v for k, v in inc.residents.items() if k != "US-other"),
            "obligations": [
                {"regime": o.regime, "audience": o.audience,
                 "deadline": o.deadline.isoformat() if o.deadline
                 else None, "rule": o.rule, "source": o.source}
                for o in obs]}
        print(lv, n, n_pi, inc.ftc_consumers, len(obs),
              sorted({o.regime + ":" + o.audience for o in obs}))
    (HERE / "scope_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
