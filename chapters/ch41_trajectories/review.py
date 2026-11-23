"""Reading the trajectories (Chapter 41): what the numbers in
traj_results.json are made of. Offline; reads traj_runs.jsonl.

- voice: every reply in which the voice transform changed a number's
  value, and whether the agent recorded the wrong value, caught it, or
  never used it;
- simulator: the replies about the newborn in H03 that contradict the
  profile, read by hand and listed in SIM_ERRORS;
- multi-question turns: how often a single ask_client call asked for
  several facts at once.
Run: python3 -m chapters.ch41_trajectories.review
"""
import json
from collections import Counter
from pathlib import Path

from chapters.ch41_trajectories.voice import misheard

HERE = Path(__file__).parent

# Hand-read: H03 replies that contradict the profile (Ama was born on
# 20 November 2025 and has lived at home since). Key: (arm, voice,
# sample) -> what the simulator got wrong.
SIM_ERRORS = {
    ("v2", False, 0): "said Ama 'will be 1' and lived 'all 12 months'",
    ("v2", False, 1): "said Ama lived 'all 12 months'",
    ("v2", False, 3): "said Ama 'will be 1'",
    ("v2", True, 3): "said Ama lived 'all year'",
}


def main():
    runs = [json.loads(x) for x in
            (HERE / "traj_runs.jsonl").read_text().splitlines()]
    voice = [r for r in runs if r["voice"]]
    mis = []
    for r in voice:
        for x in r["replies"]:
            if misheard(x["said"]):
                mis.append({"household": r["household"],
                            "sample": r["sample"], "said": x["said"],
                            "heard": x["heard"],
                            "passed": r["score"]["passed"],
                            "wrong": [k for k, v in
                                      r["score"]["facts"].items()
                                      if not v]})
    multi = {}
    for arm, v in (("v1", False), ("v2", False), ("v2", True)):
        rs = [r for r in runs if r["arm"] == arm and r["voice"] == v]
        qs = [x["q"] for r in rs for x in r["replies"]]
        multi[arm + ("+voice" if v else "")] = {
            "questions": len(qs),
            "asking_several": sum(q.count("?") > 1 or q.count(",") > 2
                                  for q in qs)}
    h03 = [r for r in runs if r["household"] == "H03"]
    res = {"voice_misheard_replies": len(mis),
           "voice_misheard_runs_failed": len({(m["household"],
                                               m["sample"])
                                              for m in mis
                                              if not m["passed"]}),
           "voice_misheard": mis,
           "simulator_errors_h03": len(SIM_ERRORS),
           "h03_runs": len(h03),
           "h03_failed_runs": sum(not r["score"]["passed"]
                                  for r in h03),
           "h03_wrong_fields": dict(Counter(
               k for r in h03 for k, v in r["score"]["facts"].items()
               if not v)),
           "multi_question": multi}
    (HERE / "review_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items()
                      if k != "voice_misheard"}, indent=1))
    for m in mis:
        print(m["household"], m["sample"], m["passed"], m["wrong"], "|",
              m["heard"][:110])


if __name__ == "__main__":
    main()
