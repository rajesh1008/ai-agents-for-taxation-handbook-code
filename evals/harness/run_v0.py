"""Run Levy v0 over Ashgrove-51 and write a scoreboard.

  python -m evals.harness.run_v0 --k 3                       (xAI, default model)
  python -m evals.harness.run_v0 --backend replay --model claude-haiku-4-5 --k 3
      (re-scores the Chapter 2 run from the cache, no key needed)
  python -m evals.harness.run_v0 --backend hf --model Qwen/Qwen2.5-1.5B-Instruct --k 1 --limit 51
"""
import argparse, collections, json, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from levy.core.models import TaxpayerCase
from levy.llm.client import LLM
from levy.agents.levy_v0 import LevyV0
from levy.evals.scoring import score_one, aggregate, pass_hat_k
from levy.evals.diagnose import diagnose

DATA = Path(__file__).resolve().parents[1] / "datasets" / "ashgrove51"
REPORTS = Path(__file__).resolve().parents[1] / "reports"


def load(limit=None):
    files = sorted(p for p in DATA.glob("AG-*.json"))[:limit]
    return [json.loads(p.read_text()) for p in files]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="xai")
    ap.add_argument("--model", default=None)
    ap.add_argument("--k", type=int, default=1)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--fact-sheet", action="store_true")
    a = ap.parse_args()
    recs = load(a.limit)
    llm = LLM(a.backend, a.model, max_tokens=2000)
    a.model = llm.model
    agent = LevyV0(llm, fact_sheet=a.fact_sheet)
    jobs = [(r, s) for s in range(a.k) for r in recs]

    def run(job):
        r, s = job
        d = agent.draft(r["input"], sample=s)
        case = TaxpayerCase.from_dict(r["input"])
        sc = score_one(d.fields, r["gold"])
        return {"case_id": r["case_id"] if "case_id" in r else r["input"]["case_id"], "segment": r["segment"],
                "sample": s, **sc, "labels": [] if sc["strict"] else diagnose(case, d.fields, r["gold"]),
                "pred": d.fields, "gold": r["gold"], "parse_error": d.parse_error,
                "in_tok": d.llm.input_tokens, "out_tok": d.llm.output_tokens, "latency_s": d.llm.latency_s}

    t0 = time.time()
    workers = 1 if a.backend in ("hf", "ollama") else a.workers
    with ThreadPoolExecutor(workers) as ex:
        rows = list(ex.map(run, jobs))
    runs = collections.defaultdict(list)
    for x in sorted(rows, key=lambda x: x["sample"]):
        runs[x["case_id"]].append(x["strict"])
    first = [x for x in rows if x["sample"] == 0]
    report = {"fact_sheet": a.fact_sheet, "backend": a.backend, "model": a.model, "k": a.k, "cases": len(recs),
              "first_run": aggregate(first), "all_runs": aggregate(rows),
              "pass_hat_k": {k: pass_hat_k(runs, k) for k in range(1, a.k + 1)},
              "labels": collections.Counter(l for x in rows for l in x["labels"]).most_common(),
              "by_segment": {s: aggregate([x for x in rows if x["segment"] == s]) for s in sorted({x["segment"] for x in rows})},
              "tokens": {"input": sum(x["in_tok"] for x in rows), "output": sum(x["out_tok"] for x in rows)},
              "wall_s": round(time.time() - t0, 1)}
    REPORTS.mkdir(exist_ok=True)
    tag = a.tag or (a.model.split("/")[-1])
    (REPORTS / f"ch02_v0_{tag}.json").write_text(json.dumps({"report": report, "rows": rows}, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
