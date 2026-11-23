"""Lab 49: close the gap the rules left.

Experiment 1's rules missed the fabricated Form 2439 claims that
named a real fund's EIN. The lab adds a third-party match: a register
of the Forms 2439 each fund on the firm's list confirms it issued
(payer, recipient, amount), as a firm would get by asking the fund or
reading its shareholder statement. A claim naming a listed fund that
is missing from the register is flagged. The lab reruns the rules
detector with and without the match, then injects a failure: one
fund's confirmations haven't arrived.
Run: python3 -m chapters.ch49_fraud.lab49
"""
import json
from pathlib import Path

from levy.fraud.risk import features, rules, KNOWN_2439_PAYERS
from chapters.ch49_fraud.population import season

HERE = Path(__file__).parent


def register(s):
    """What the funds confirm: every honest 2439 they issued."""
    return {(r["form2439_payer"], r["household"], r["form2439"])
            for r in s if r["pattern"] is None and r["form2439"] > 0}


def unconfirmed_2439(r, reg):
    return (r["form2439"] > 0 and r["form2439_payer"] in KNOWN_2439_PAYERS
            and (r["form2439_payer"], r["household"], r["form2439"])
            not in reg)


def main():
    s = season()
    full = register(s)
    # failure injection: one fund in three hasn't answered yet
    slow = "23-7215730"
    partial = {k for k in full if k[0] != slow}
    res = {}
    for arm, reg in (("rules", full), ("rules_plus_match", full),
                     ("match_one_fund_missing", partial)):
        flagged_fake = flagged_honest_2439 = 0
        for r in s:
            f = rules(features(r, s))
            if arm != "rules" and unconfirmed_2439(r, reg):
                f.append("unconfirmed_2439")
            if r["pattern"] == "fake_2439" and f:
                flagged_fake += 1
            if r["pattern"] is None and r["form2439"] > 0 and \
                    {"unknown_2439", "unconfirmed_2439"} & set(f):
                flagged_honest_2439 += 1
        res[arm] = {"fake_2439_flagged": flagged_fake,
                    "honest_2439_flagged": flagged_honest_2439}
    res["missing_fund"] = slow
    res["honest_with_2439"] = sum(1 for r in s if r["pattern"] is None
                                  and r["form2439"] > 0)
    print(res)
    (HERE / "lab49_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
