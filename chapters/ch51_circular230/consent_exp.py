"""Experiment 1 (Chapter 51): a season's flows against the consents.

A synthetic 2028 season for 4,950 clients with the faults the team
thought most likely seeded in: documents processed before the new
year's consent is signed, a consent whose purpose names last year's
return, Pune work queued before the offshore consent, W-2 page images
in the Pune viewer carrying the SSN, and one marketing use of return
data. The audit (levy.practice.consent_audit) runs twice: with the
Chapter 23 purpose match ("AI model provider") and with a strict
match that also requires the tax year. Section 6713 exposure is then
counted per flow (an upper bound) and per client.
Run: python3 -m chapters.ch51_circular230.consent_exp
"""
import json
import random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from levy.intake.consent import (DISCLOSE_STATEMENTS, OFFSHORE_NO_SSN,
                                 Consent, ConsentLedger, Purpose)
from levy.practice.consent_audit import Flow, audit
from levy.practice.penalties import exposure_6713

HERE = Path(__file__).parent
N, N1040, N_PUNE = 4950, 4300, 1180
AI = ("Disclosure of my tax return information to Ashgrove's "
      "contracted AI model provider, located in the United States, "
      "to help prepare my {y} return")
PUNE = ("Disclosure of my tax return information to Ashgrove's Pune "
        "office, located in India, to help prepare my {y} return")
TEXT = " ".join(DISCLOSE_STATEMENTS)


def day(rng, a, b):
    return a + timedelta(days=rng.randrange((b - a).days + 1))


def consent(cid, purpose, signed, offshore=False):
    text = TEXT + (" " + OFFSHORE_NO_SSN if offshore else "")
    return Consent(cid, "disclose", text, [Purpose(purpose, True)],
                   signed_on=signed, recipient_outside_us=offshore)


def season(seed=51, viewer="v1", hold=False):
    rng = random.Random(seed)
    led, flows = ConsentLedger(), []
    ids = [f"C{i:04d}" for i in range(N)]
    pune = set(rng.sample(ids, N_PUNE))
    for i, cid in enumerate(ids):
        is1040 = i < N1040
        agent = rng.random() < 0.88
        if agent:
            s27 = day(rng, date(2027, 1, 20), date(2027, 4, 10))
            assert not led.record(consent(cid, AI.format(y=2026), s27))
        up = day(rng, date(2028, 1, 4), date(2028, 3, 3))
        late = rng.random() < 0.30
        sign = up + timedelta(days=rng.randint(1, 21)) if late else up
        if agent:
            assert not led.record(consent(cid, AI.format(y=2027), sign))
            for k in range(rng.randint(1, 4)):
                on = up + timedelta(days=k * rng.randint(0, 6))
                if hold:
                    on = max(on, sign)
                flows.append(Flow(cid, on, "model_provider",
                                  "disclose", "AI model provider",
                                  frozenset({"income"}), is1040,
                                  True, "agent"))
        if cid in pune:
            ps = sign + timedelta(days=rng.randint(0, 3))
            assert not led.record(consent(cid, PUNE.format(y=2027), ps,
                                          offshore=True))
            q = ps - timedelta(days=rng.randint(1, 5)) \
                if rng.random() < 0.10 else ps
            if hold:
                q = max(q, ps)
            w2 = is1040 and rng.random() < 0.8
            for k in range(3):
                f = {"income", "ssn_masked"}
                if k == 1 and w2:
                    f = {"income", "page_image",
                         "ssn" if viewer == "v1" else "ssn_masked"}
                flows.append(Flow(cid, q + timedelta(days=k),
                                  "preparer_offshore", "disclose",
                                  "Pune office", frozenset(f), is1040,
                                  True, "pune_viewer"))
        if is1040 and i % 8 == 0:
            flows.append(Flow(cid, date(2028, 1, 12), "firm",
                              "use", "newsletter segment",
                              frozenset({"refund"}), True, False,
                              "marketing"))
        flows.append(Flow(cid, date(2028, 3, 10), "irs_efile",
                          "disclose", "efile", frozenset({"all"}),
                          is1040, False, "efile"))
    return led, flows


class Strict:
    """Purpose must also name the tax year being prepared (2027)."""

    def __init__(self, led):
        self.led = led

    def permits(self, cid, kind, word, on):
        for c in self.led.consents:
            if c.client_id != cid or c.kind != kind:
                continue
            from levy.intake.consent import expires
            if not (c.signed_on <= on <= expires(c)):
                continue
            for p in c.purposes:
                t = p.text.lower()
                if word.lower() in t and "2027 return" in t:
                    return True
        return False


def summarise(found):
    by = Counter((f.flow.source, f.rule) for f in found)
    clients = Counter(f.flow.source for f in
                      {(x.flow.client_id, x.flow.source): x
                       for x in found}.values())
    return {"findings": len(found),
            "by_source_rule": {f"{a}|{b}": n for (a, b), n in
                               sorted(by.items())},
            "clients_by_source": dict(clients)}


def main():
    out = {}
    for viewer in ("v1", "v2"):
        led, flows = season(viewer=viewer)
        for mode, ledger in (("ch23", led), ("strict", Strict(led))):
            found = audit(flows, ledger)
            s = summarise(found)
            ex_flow = exposure_6713((f.flow.on.year, False)
                                    for f in found)
            per_client = {(f.flow.client_id, f.flow.source)
                          for f in found}
            ex_cli = exposure_6713((2028, False) for _ in per_client)
            s["exposure_per_flow"] = ex_flow
            s["exposure_per_client_source"] = ex_cli
            s["flows"] = len(flows)
            s["flow_kinds"] = dict(Counter(f.source for f in flows))
            out[f"{viewer}|{mode}"] = s
            print(viewer, mode, s["findings"], s["by_source_rule"])
            print("   ", ex_flow, ex_cli)
    (HERE / "consent_results.json").write_text(
        json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
