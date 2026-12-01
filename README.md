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
chapters/chNN_*/      one folder per section of a chapter (see the
                      table below): labs, scripts, tests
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

A few experiments in Chapters 1 to 6 were recorded on an earlier
hosted model, and the book reports those results under that model's
name. Their responses are in the cache and replay without any key;
rerunning them live uses xAI unless you choose another backend.

## Chapters

The book has 29 chapters. Each chapter combines two or three major
sections, and each section has its own code folder, so the folder
numbers (01 to 69) are stable identifiers rather than chapter numbers.
The interview material is in Appendix J, with its code in
`ch68_interview`.

| Chapter | Section | Folder |
|---|---|---|
| **1.** A Return That Looked Right, and an Agent in One Afternoon | A Return That Looked Right | `ch01_return_that_looked_right` |
|  | An End-to-End Tax Agent in One Afternoon | `ch02_levy_v0` |
| **2.** Tax, LLMs, Agents and the Work Map from First Principles | Tax from First Principles for Engineers | `ch03_tax_first_principles` |
|  | LLMs and Agents from First Principles for Tax Professionals | `ch04_llm_agent_basics` |
|  | The Tax Work Map | `ch05_work_map` |
| **3.** The Books, from Ledgers and Close to Payables and Payroll | The Books Beneath Every Return | `ch06_books` |
|  | Close, Reconciliation and Cleanup | `ch07_close` |
|  | Receivables, Payables, Payroll and Information Returns | `ch08_ar_ap_payroll` |
| **4.** Individual and Business Returns | The Individual Return | `ch09_individual_return` |
|  | Business Entities and Their Returns | `ch10_business_returns` |
| **5.** Indirect, Corporate and International Tax, and the Calendar of Duties | Sales Tax, VAT and GST | `ch11_indirect_tax` |
|  | Corporate and International Tax | `ch12_corporate_international` |
|  | The Calendar, Notices, Audits and Professional Duty | `ch13_calendar_notices` |
| **6.** The Authority Corpus and Tax Documents | The Authority Corpus | `ch14_authority_corpus` |
|  | Reading Tax Documents | `ch15_documents` |
| **7.** Retrieval and the Tax Knowledge Graph | Retrieval over the Tax Code | `ch16_retrieval` |
|  | A Tax Ontology and Knowledge Graph | `ch17_tax_graph` |
| **8.** Rules as Code, Neuro-symbolic Reasoning and Context | Rules as Code | `ch18_rules_as_code` |
|  | Neuro-symbolic Tax Reasoning | `ch19_neurosymbolic` |
|  | Context Engineering for Tax Agents | `ch20_context` |
| **9.** Agent Architectures, Tools, MCP and A2A | Agent Architectures for Tax Work | `ch21_architectures` |
|  | Tools, MCP and A2A for Tax Systems | `ch22_tools_mcp_a2a` |
| **10.** Intake and Bookkeeping Agents | The Intake and Readiness Agent | `ch23_intake` |
|  | Bookkeeping and Reconciliation Agents | `ch24_bookkeeping_agents` |
| **11.** Preparation and Review Agents | The Return-Preparation Agent | `ch25_preparer` |
|  | The Review Agent | `ch26_reviewer` |
| **12.** Indirect-Tax, Corporate and Transfer-Pricing Agents | Indirect-tax agents | `ch27_indirect_agents` |
|  | Corporate, international and transfer-pricing agents | `ch28_corporate_agents` |
| **13.** Research, Planning and Controversy Agents | Tax research and planning agents | `ch29_research_planning` |
|  | Notices, audits and controversy agents | `ch30_controversy` |
| **14.** Payroll, Household and Support Agents | Payroll and information-reporting agents | `ch31_payroll_agents` |
|  | Agents for individuals and households | `ch32_household_agents` |
|  | Agents inside tax-software support operations | `ch33_support_ops` |
| **15.** Tax Hallucinations and Deterministic Arithmetic | The anatomy of tax hallucinations | `ch34_hallucination_taxonomy` |
|  | Arithmetic, tables and determinism | `ch35_arithmetic` |
| **16.** Citations, Verifiers and Schema Gates | Citations, grounding and verifiers | `ch36_citations_verifiers` |
|  | Structured outputs and schema gates | `ch37_schema_gates` |
| **17.** Evaluation from First Principles, and Gold Sets with CPAs | Evaluation from first principles for tax | `ch38_eval_foundations` |
|  | Gold sets with CPAs | `ch39_gold_sets` |
| **18.** Judges, Trajectories and Simulated Taxpayers | Judges for tax work, and their limits | `ch40_judges` |
|  | Trajectories and simulated taxpayers | `ch41_trajectories` |
| **19.** Statistics, Release Gates and the Season Pilot | Statistics, variance and release gates | `ch42_stats_gates` |
|  | Online evaluation, shadow mode and the season pilot | `ch43_online_eval` |
| **20.** Threat Models and Taxpayer PII | Threat-modelling a tax agent | `ch44_threat_model` |
|  | PII and taxpayer data | `ch45_pii` |
| **21.** Least Privilege, Prompt Injection and the Tool Supply Chain | Identity, least privilege and the money path | `ch46_least_privilege` |
|  | Prompt injection through tax documents | `ch47_injection` |
|  | MCP, supply chain and sandboxing | `ch48_mcp_supply_chain` |
| **22.** Fraud, Detection and Incident Response | Fraud, identity theft and adversarial taxpayers | `ch49_fraud` |
|  | Detection, incident response and breach notification | `ch50_incident_response` |
| **23.** Circular 230 and the Security Rules | Circular 230 and the practitioner's duties | `ch51_circular230` |
|  | The security rules | `ch52_security_rules` |
| **24.** Privacy, AI Regulation and the Trust Pack | Privacy across jurisdictions | `ch53_privacy` |
|  | AI regulation and the tax authorities | `ch54_ai_regulation` |
|  | The trust pack | `ch55_trust_pack` |
| **25.** Economics and Model Strategy | The economics of tax agents | `ch56_economics` |
|  | Gateways, routing and small models | `ch57_model_strategy` |
| **26.** Human Review, Seasonality and Observability | Human review that means something | `ch58_human_review` |
|  | Seasonality, capacity and degradation | `ch59_seasonality` |
|  | Observability, lineage and record retention | `ch60_observability` |
| **27.** The Tax-AI Market and the People Who Run It | The tax-AI market, and whether to build, buy or configure | `ch61_build_buy` |
|  | People, skills and change in tax practice | `ch62_people` |
| **28.** Three Workshops, End to End: the Carters, Lakeview and Northbridge | The Carter household, end to end | `ch63_workshop_household` |
|  | Lakeview Bakery, end to end | `ch64_workshop_small_business` |
|  | Northbridge Components, end to end | `ch65_workshop_multinational` |
| **29.** Patterns, Leadership and Where This Is Going | Patterns and anti-patterns | `ch66_patterns` |
|  | Leading a tax-AI programme | `ch67_programme` |
|  | Where this is going | `ch69_future` |
| **App. J** | The tax-AI interview, from both sides | `ch68_interview` |

Each folder has a README with its commands, and `sources/` where the
section records what it checked and when (`sources/sources.txt`, with URLs and check
dates). Short extracts of official texts that the code reads are included.
Full downloaded documents (PDFs, web pages, spreadsheets) and third-party
copyrighted reports are **not redistributed**; fetch them from the URLs in
`sources.txt` if you want the originals.

Folder READMEs and code comments keep the folder's own number ("Chapter 35"
in `ch35_arithmetic`); the table above gives the chapter it belongs to in the
book.

**Not included.** The book's manuscript, and the dense-retrieval embedding cache (`evals/embeddings/`, about
46 MB), which `levy.retrieval.dense` rebuilds on first use with the local
`BAAI/bge-small-en-v1.5` model.

## Continuous integration

`docs/ci/evals.yml` is the GitHub Actions workflow from Chapter 19 (folder `ch42_stats_gates`): pull
requests replay the cache and run the tests and the desk gate. Copy it to
`.github/workflows/` to enable it; its nightly live job is commented out
until you add `XAI_API_KEY` as a repository secret.

## License

Copyright 2026 Rajesh Ranjan Mahapatra. Apache License 2.0. See `LICENSE`
and `NOTICE`.
