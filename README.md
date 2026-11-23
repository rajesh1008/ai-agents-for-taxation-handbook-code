# Levy: code for *The AI Agents for Taxation Handbook*

Companion code for the book by Rajesh Ranjan Mahapatra. **Educational
only; not tax, legal or accounting advice. All taxpayers and data are
synthetic.**

## Layout

```
levy/                 the system built through the book
  core/               money (Decimal only), models, schedules,
                      authorities and tax periods
  rules/ty2025.py     fenced TY2025 Form 1040 engine (gold answers)
  llm/client.py       cached LLM client (xai default; ollama, llamacpp,
                      hf local; replay offline)
  agents/             Levy v0 prompt, the agent loop, autonomy gate
  evals/              scoring (strict, lenient, line, pass^k), diagnoser
evals/
  datasets/           Ashgrove-51 generator and the 51 synthetic cases
  harness/            run_v0.py
  reports/            scored runs used in the book
  cache/              cached model responses (re-score for free)
chapters/chNN_*/      one folder per chapter: labs, scripts, tests
tests/                engine tests
```

## Quick start

```bash
pip install -r requirements.txt
pytest -q                                   # offline: replays the cache
python -m chapters.ch03_tax_first_principles.four_countries
python -m chapters.ch05_work_map.score
```

**Models.** Labs that call a hosted model use xAI's API by default:
the key is read from `XAI_API_KEY` or `~/.secrets/xai.env` and never
printed, and the model from `XAI_MODEL` (default
`grok-4.20-0309-non-reasoning`). Every response is cached in
`evals/cache`, so every reported run re-scores **without a key** and
without network access (`LEVY_BACKEND=replay`, which the test suite
sets for you). To run fully locally, use `--backend ollama` (or
`llamacpp`, `hf`) with a model you have pulled.

A few experiments in Chapters 2 to 15 were recorded on an earlier
hosted model, and the book reports those results under that model's
name. Their responses are in the cache and replay without any key;
rerunning them live uses xAI unless you choose another backend.

## Chapters

| Chapter | Folder | Title |
|---|---|---|
| 1 | `ch01_return_that_looked_right` | A Return That Looked Right |
| 2 | `ch02_levy_v0` | An End-to-End Tax Agent in One Afternoon |
| 3 | `ch03_tax_first_principles` | Tax from First Principles for Engineers |
| 4 | `ch04_llm_agent_basics` | LLMs and Agents from First Principles for Tax Professionals |
| 5 | `ch05_work_map` | The Tax Work Map |
| 6 | `ch06_books` | The Books Beneath Every Return |
| 7 | `ch07_close` | Close, Reconciliation and Cleanup |
| 8 | `ch08_ar_ap_payroll` | Receivables, Payables, Payroll and Information Returns |
| 9 | `ch09_individual_return` | The Individual Return |
| 10 | `ch10_business_returns` | Business Entities and Their Returns |
| 11 | `ch11_indirect_tax` | Indirect Tax: Sales Tax, VAT and GST |
| 12 | `ch12_corporate_international` | Corporate and International Tax |
| 13 | `ch13_calendar_notices` | The Calendar, Notices, Audits and Professional Duty |
| 14 | `ch14_authority_corpus` | The Authority Corpus |
| 15 | `ch15_documents` | Reading Tax Documents |
| 16 | `ch16_retrieval` | Retrieval over the Tax Code |
| 17 | `ch17_tax_graph` | A Tax Ontology and Knowledge Graph |
| 18 | `ch18_rules_as_code` | Rules as Code |
| 19 | `ch19_neurosymbolic` | Neuro-symbolic Tax Reasoning |
| 20 | `ch20_context` | Context Engineering for Tax Agents |
| 21 | `ch21_architectures` | Agent Architectures for Tax Work |
| 22 | `ch22_tools_mcp_a2a` | Tools, MCP and A2A for Tax Systems |
| 23 | `ch23_intake` | The Intake and Readiness Agent |
| 24 | `ch24_bookkeeping_agents` | Bookkeeping and Reconciliation Agents |
| 25 | `ch25_preparer` | The Return-Preparation Agent |
| 26 | `ch26_reviewer` | The Review Agent |
| 27 | `ch27_indirect_agents` | Indirect-tax agents |
| 28 | `ch28_corporate_agents` | Corporate, international and transfer-pricing agents |
| 29 | `ch29_research_planning` | Tax research and planning agents |
| 30 | `ch30_controversy` | Notices, audits and controversy agents |
| 31 | `ch31_payroll_agents` | Payroll and information-reporting agents |
| 32 | `ch32_household_agents` | Agents for individuals and households |
| 33 | `ch33_support_ops` | Agents inside tax-software support operations |
| 34 | `ch34_hallucination_taxonomy` | The anatomy of tax hallucinations |
| 35 | `ch35_arithmetic` | Arithmetic, tables and determinism |
| 36 | `ch36_citations_verifiers` | Citations, grounding and verifiers |
| 37 | `ch37_schema_gates` | Structured outputs and schema gates |
| 38 | `ch38_eval_foundations` | Evaluation from first principles for tax |
| 39 | `ch39_gold_sets` | Gold sets with CPAs |
| 40 | `ch40_judges` | Judges for tax work, and their limits |
| 41 | `ch41_trajectories` | Trajectories and simulated taxpayers |
| 42 | `ch42_stats_gates` | Statistics, variance and release gates |
| 43 | `ch43_online_eval` | Online evaluation, shadow mode and the season pilot |
| 44 | `ch44_threat_model` | Threat-modelling a tax agent |
| 45 | `ch45_pii` | PII and taxpayer data |
| 46 | `ch46_least_privilege` | Identity, least privilege and the money path |
| 47 | `ch47_injection` | Prompt injection through tax documents |
| 48 | `ch48_mcp_supply_chain` | MCP, supply chain and sandboxing |
| 49 | `ch49_fraud` | Fraud, identity theft and adversarial taxpayers |
| 50 | `ch50_incident_response` | Detection, incident response and breach notification |
| 51 | `ch51_circular230` | Circular 230 and the practitioner's duties |
| 52 | `ch52_security_rules` | The security rules |
| 53 | `ch53_privacy` | Privacy across jurisdictions |
| 54 | `ch54_ai_regulation` | AI regulation and the tax authorities |
| 55 | `ch55_trust_pack` | The trust pack |
| 56 | `ch56_economics` | The economics of tax agents |
| 57 | `ch57_model_strategy` | Model strategy: gateways, routing and small models |
| 58 | `ch58_human_review` | Human review that means something |
| 59 | `ch59_seasonality` | Seasonality, capacity and degradation |
| 60 | `ch60_observability` | Observability, lineage and record retention |
| 61 | `ch61_build_buy` | Build, buy or configure: the tax-AI market |
| 62 | `ch62_people` | People, skills and change in tax practice |
| 63 | `ch63_workshop_household` | Workshop: the Carter household, end to end |
| 64 | `ch64_workshop_small_business` | Workshop: Lakeview Bakery, end to end |
| 65 | `ch65_workshop_multinational` | Workshop: Northbridge Components, end to end |
| 66 | `ch66_patterns` | Patterns and anti-patterns |
| 67 | `ch67_programme` | Leading a tax-AI programme |
| 68 | `ch68_interview` | The tax-AI interview, from both sides |
| 69 | `ch69_future` | Where this is going |

Each folder has a README with its commands, and `sources/` where the chapter
records what it checked and when (`sources/sources.txt`, with URLs and check
dates). Short extracts of official texts that the code reads are included.
Full downloaded documents (PDFs, web pages, spreadsheets) and third-party
copyrighted reports are **not redistributed**; fetch them from the URLs in
`sources.txt` if you want the originals.

**Not included.** The book's manuscript (one test that reads it is skipped
here), and the dense-retrieval embedding cache (`evals/embeddings/`, about
46 MB), which `levy.retrieval.dense` rebuilds on first use with the local
`BAAI/bge-small-en-v1.5` model.

## Continuous integration

`docs/ci/evals.yml` is the GitHub Actions workflow from Chapter 42: pull
requests replay the cache and run the tests and the desk gate. Copy it to
`.github/workflows/` to enable it; its nightly live job is commented out
until you add `XAI_API_KEY` as a repository secret.

## License

Copyright 2026 Rajesh Ranjan Mahapatra. Apache License 2.0. See `LICENSE`
and `NOTICE`.
