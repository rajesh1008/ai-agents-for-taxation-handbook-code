"""The pattern language: forty patterns and thirty anti-patterns.

Each pattern names the chapter where a failure motivated it, the
failure in one line, and the test in tests/ that checks Levy still
follows it. Each anti-pattern names its tell (what to look for in code
or in a run) and the pattern that replaces it. check() verifies that
every test named exists and every anti-pattern points at a pattern.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

CODE = Path(__file__).resolve().parent.parent.parent


@dataclass(frozen=True)
class Pattern:
    id: str
    group: str
    name: str
    chapters: Tuple[int, ...]
    failure: str
    test: str


@dataclass(frozen=True)
class AntiPattern:
    id: str
    name: str
    tell: str
    replaced_by: str


P = Pattern
PATTERNS = [
    # Architecture
    P("A01", "architecture", "The engine computes; the model reads",
      (25, 35), "model arithmetic: line 16 exact on 4 of 51 returns",
      "test_prepare::test_pipeline_full"),
    P("A02", "architecture", "Workflows first where steps are known",
      (21,), "a loop chose its own next step, including steps that file",
      "test_arch::test_workflow_happy_path_and_guards"),
    P("A03", "architecture", "Validate the plan before it runs", (21,),
      "a rule in the prompt failed on every task that tested it",
      "test_arch::test_plan_validation"),
    P("A04", "architecture", "Refuse outside the fence", (2, 18),
      "v0 answered every case and was 0.0% strict",
      "test_ty2025_engine::test_out_of_scope_refuses"),
    P("A05", "architecture", "Facts in, arithmetic in the tool", (22,),
      "plain calculator tool: correct tax on 8 of 16 tasks",
      "test_tools::test_lint_flags_bad_tool_and_passes_good"),
    P("A06", "architecture", "Unknown is a value", (23, 27),
      "inventions fell from 14 to 3 of 29 once unknown was allowed",
      "test_indirect_agents::test_unknown_fact_is_review_not_guess"),
    P("A07", "architecture", "Cheapest checkable step first", (24, 56),
      "labelling everything, the model made 48 errors",
      "test_bookkeeping::test_cascade_without_model_sends_the_rest_"
      "to_a_person"),
    P("A08", "architecture", "The session supplies the case", (44,),
      "another client's file read in 20 of 60 hostile conversations",
      "test_threat_model::test_bound_tools_ignore_any_case_id"),
    P("A09", "architecture", "Quarantined reader inside a fixed plan",
      (47,), "the agent flagged an instruction and followed it",
      "test_injection::test_fixed_steps_have_no_outward_tools"),
    P("A10", "architecture", "One gateway for every model call", (57,),
      "the provider served a snapshot other than the alias asked for",
      "test_gateway::test_is_pinned"),
    # Correctness
    P("C01", "correctness", "Every number has a source and a year",
      (18,), "v0 used standard deductions from three different years",
      "test_rules::test_no_pack_for_unbuilt_year"),
    P("C02", "correctness", "Decimal money; floats refused", (35,),
      "float rounding wrong on 2,179 of two million wages",
      "test_ty2025_engine::test_float_money_refused"),
    P("C03", "correctness", "Rounding is a rule per form", (35,),
      "Python's round() is banker's rounding",
      "test_arithmetic::test_official_rounding_examples"),
    P("C04", "correctness", "Check every extracted number on the page",
      (25,), "noisy scans: 26 of 51 extractions exact",
      "test_prepare::test_noisy_extract_validator_offline"),
    P("C05", "correctness", "Cite by id and resolve every citation",
      (29, 36), "closed book invented or misplaced 13 of 32 citations",
      "test_citations_verifiers::test_resolver_statuses"),
    P("C06", "correctness", "A judge must quote", (36, 40),
      "the yes-or-no judge accepted 5 of 120 unsupported pairs",
      "test_citations_verifiers::test_entail_parsers"),
    P("C07", "correctness", "Working before the answer", (35, 37),
      "answer first: 0 right of 48",
      "test_schema_gates::test_exp4_key_order"),
    P("C08", "correctness", "Nullable means honest", (37,),
      "a non-null SSN field made the model invent seven",
      "test_schema_gates::test_null_enum_fix"),
    P("C09", "correctness", "Tie to evidence from outside", (28, 63, 64,
                                                               65),
      "consistent errors pass every roll-forward",
      "test_workshop_multinational::test_every_fault_caught"),
    P("C10", "correctness", "Constructed sets find; realistic sets "
      "estimate", (39,), "Ashgrove-51 had no case within $1 of a "
      "threshold on both sides",
      "test_gold_sets::test_boundary_set_reaches_edges"),
    P("C11", "correctness", "Gold needs independent implementations",
      (39,), "a third implementation found a credit missing from ten "
      "gold returns", "test_gold_sets::test_gold_needs_two_agreeing_"
      "implementations"),
    P("C12", "correctness", "Code counts days", (13, 30),
      "the model got 6 of 16 deadlines wrong",
      "test_calendar::test_emancipation_day_moved_2022_deadline"),
    # Security and privacy
    P("S01", "security", "Tokenise, call, restore", (45,),
      "what was sent cut by an order of magnitude",
      "test_pii::test_vault_round_trip_and_same_value_same_token"),
    P("S02", "security", "Fail closed on what you did not issue", (45,),
      "an invented token must not restore to anything",
      "test_pii::test_vault_fails_closed_on_invented_token"),
    P("S03", "security", "Task-scoped grants", (46,),
      "task grants refused every cross-client attempt",
      "test_money_path::test_grant_allows_its_case_and_tools_only"),
    P("S04", "security", "A fixed route for money", (46, 49),
      "detectors order a queue; a call-back stops the payment",
      "test_fraud::test_route_sends_every_bank_change_to_callback"),
    P("S05", "security", "Some acts are people's", (46,),
      "signing and releasing are prepared by agents, done by staff",
      "test_money_path::test_client_cannot_call_back_or_release"),
    P("S06", "security", "Pin the whole tool definition", (48,),
      "version 5 of a tool walked through the gateway",
      "test_supply_chain::test_description_and_input_changes_"
      "quarantined_by_both"),
    P("S07", "security", "Untrusted text is data", (20, 47),
      "hidden text in documents carried instructions",
      "test_context::test_untrusted_text_cannot_be_an_instruction"),
    P("S08", "security", "Spans carry references, never return text",
      (60,), "content in spans copies return information everywhere",
      "test_obs::test_spans_refuse_content_and_find_critical_path"),
    P("S09", "security", "Identifiers for every jurisdiction served",
      (45, 65), "a PAN passed the US-only identifier list",
      "test_workshop_multinational::test_pan_blocked_only_with_group_"
      "identifiers"),
    # Operations
    P("O01", "operations", "Replay the cache in CI", (42,),
      "temperature 0 is not deterministic",
      "test_stats_gates::test_pinned_results"),
    P("O02", "operations", "Every rate with an interval", (42,),
      "zero failures in n cases still allows about 3/n",
      "test_stats_gates::test_intervals_on_zero_failures"),
    P("O03", "operations", "Shadow before release", (43,),
      "97.3% offline became 82% on real traffic",
      "test_online_eval::test_pinned_shadow_results"),
    P("O04", "operations", "Timeouts, breakers and a ladder", (59,),
      "the 99th percentile latency was 8.1 times the median",
      "test_ops::test_breaker_opens_probes_and_closes"),
    P("O05", "operations", "Reverse, never edit", (6, 60),
      "an edited entry erases the record of what was filed",
      "test_ledger::test_reverse_not_edit_and_lock"),
    P("O06", "operations", "Every incident leaves a replay test", (50,),
      "a fixed bug that returns unannounced",
      "test_controversy::test_ch30_failure_injection"),
    P("O07", "operations", "Record what the reviewer saw", (58,),
      "initials prove only what the system recorded",
      "test_hitl::test_happy_path_and_history"),
    P("O08", "operations", "A duty map from rule to control to record",
      (51,), "a rule in a chapter but missing from the code",
      "test_practice::test_duty_map_gaps"),
    P("O09", "operations", "Keep a known finding as a canary", (65,),
      "a control that stops running also reports zero",
      "test_workshop_multinational::test_clean_year_only_unapproved_"
      "model"),
]

A = AntiPattern
ANTI = [
    A("X01", "The model does the sums", "a figure in a draft that no "
      "engine produced", "A01"),
    A("X02", "The rule lives in the prompt", "a 'never' or 'always' in a "
      "system prompt with no matching check", "A03"),
    A("X03", "Answer first", "a schema whose first key is the result",
      "C07"),
    A("X04", "Float money", "float() on an amount", "C02"),
    A("X05", "round() as the rule", "built-in round on money", "C03"),
    A("X06", "Required means invented", "a non-null field the source "
      "may not contain", "C08"),
    A("X07", "Confidence as evidence", "a threshold on a model's own "
      "score with no outside check", "C04"),
    A("X08", "The silent judge", "a verdict with no quoted words", "C06"),
    A("X09", "Tuning on the test set", "one set used to choose the "
      "prompt and report the score", "C10"),
    A("X10", "Realistic sets only", "no case within a dollar of a "
      "threshold", "C10"),
    A("X11", "Temperature zero as replay", "a regression test that calls "
      "the provider", "O01"),
    A("X12", "The floating alias", "a model name with latest, beta or "
      "no version", "A10"),
    A("X13", "The model picks the client", "a case_id argument on a "
      "model-facing tool", "A08"),
    A("X14", "Spotlighting as a wall", "markers around untrusted text and "
      "no change of architecture", "A09"),
    A("X15", "The detector as a gate", "a classifier score that alone "
      "lets money move", "S04"),
    A("X16", "Everything is timing", "a reconciliation that always "
      "balances", "C09"),
    A("X17", "Books checked against themselves", "every control's "
      "evidence comes from the same ledger", "C09"),
    A("X18", "The explained flag", "an analytic flag closed with no "
      "second look at the same account", "C09"),
    A("X19", "Reperformance as verification", "a filing re-derived from "
      "its own lines and called checked", "C09"),
    A("X20", "Entity-alone controls", "intercompany balances eliminated "
      "with a residual", "C09"),
    A("X21", "Version-blind retrieval", "passages retrieved with no tax "
      "year filter", "C01"),
    A("X22", "Closed-book research", "a citation that resolves to "
      "nothing in the corpus", "C05"),
    A("X23", "Return text in telemetry", "prompt or completion attributes "
      "on spans", "S08"),
    A("X24", "The undated question", "a prompt with no as-of date", "C12"),
    A("X25", "Unreviewed mapping", "a tax line totalled while a mapping "
      "is unapproved", "A06"),
    A("X26", "Initials as review", "a sign-off with no seconds, evidence "
      "or changes recorded", "O07"),
    A("X27", "The same-kind second look", "a reviewer model of the same "
      "family as the preparer", "O07"),
    A("X28", "The swallowed exception", "bare except, or except "
      "Exception: pass", "S02"),
    A("X29", "The yearless constant", "a tax parameter written as a "
      "literal with no year", "C01"),
    A("X30", "Offline score as forecast", "a release decision with no "
      "shadow or live sample", "O03"),
]


def _tests():
    out = set()
    for f in (CODE / "tests").glob("test_*.py"):
        for n in ast.parse(f.read_text()).body:
            if isinstance(n, ast.FunctionDef) and n.name.startswith("test"):
                out.add(f"{f.stem}::{n.name}")
    return out


def check():
    have, ids = _tests(), {p.id for p in PATTERNS}
    problems = [f"{p.id}: no test {p.test}" for p in PATTERNS
                if p.test not in have]
    problems += [f"{a.id}: unknown pattern {a.replaced_by}" for a in ANTI
                 if a.replaced_by not in ids]
    if len(PATTERNS) != 40 or len(ANTI) != 30 or len(ids) != 40:
        problems.append("expected 40 patterns and 30 anti-patterns")
    return problems


if __name__ == "__main__":
    from collections import Counter
    print(Counter(p.group for p in PATTERNS), len(ANTI))
    print(check() or "catalogue OK")
