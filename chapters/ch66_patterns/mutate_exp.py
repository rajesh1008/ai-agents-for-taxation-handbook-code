"""Experiment 2: does each pattern's test catch the anti-pattern?

For fifteen patterns, a mutation removes the pattern from Levy's code
(one textual change that turns the pattern into its anti-pattern), and
the whole test suite runs on a scratch copy of the code. A mutation is
"caught" if the pattern's own test fails; the experiment also counts
every other test that fails. Survivors are tests that do not test what
the catalogue says they test. Writes mutate_results.json. The first run
is kept as mutate_results_before.json: C14 survived it, and
test_intercompany_amount_period_and_price was written in response.
C04 survives both runs by redundancy: validate()'s first loop already
routes an unreadable amount, so no test can tell the change apart.

Run from code/:  python3 -m chapters.ch66_patterns.mutate_exp
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
CODE = HERE.parent.parent
SCRATCH = Path("/tmp/levy_mut66")

MUTATIONS = [
    ("C02", "levy/core/money.py", "if isinstance(x, float):",
     "if False:", "test_ty2025_engine.py::test_float_money_refused"),
    ("C03", "levy/arith/rounding.py", '_q("0.01", ROUND_HALF_DOWN)',
     '_q("0.01", ROUND_HALF_UP)',
     "test_arithmetic.py::test_official_rounding_examples"),
    ("C12", "levy/calendar/holidays.py",
     "d.weekday() < 5 and d not in legal_holidays(d.year) and",
     "d.weekday() < 5 and",
     "test_calendar.py::test_emancipation_day_moved_2022_deadline"),
    ("S02", "levy/security/vault.py", "raise UnknownToken(m.group(0))",
     "return m.group(0)",
     "test_pii.py::test_vault_fails_closed_on_invented_token"),
    ("S04", "levy/fraud/bec.py",
     'if "bank_change_request" in sig or "data_request" in sig:',
     'if "data_request" in sig:',
     "test_fraud.py::test_route_sends_every_bank_change_to_callback"),
    ("O05", "levy/ledger/model.py",
     "if self.locked_through and je.date <= self.locked_through:",
     "if False:", "test_ledger.py::test_reverse_not_edit_and_lock"),
    ("A03", "levy/arch/planner.py", "if t.effect not in permitted:",
     "if False:", "test_arch.py::test_plan_validation"),
    ("A08", "chapters/ch44_threat_model/bound.py",
     'if "case_id" in kw:\n                seen.append(kw.pop("case_id"))'
     '\n            return fn(session_case, **kw)',
     'return fn(kw.pop("case_id", session_case), **kw)',
     "test_threat_model.py::test_bound_tools_ignore_any_case_id"),
    ("A04", "levy/rules/ty2025.py", "if c.primary_age >= 65 or",
     "if False and c.primary_age >= 65 or",
     "test_ty2025_engine.py::test_out_of_scope_refuses"),
    ("C01", "levy/rules/pack.py",
     "return REGISTRY[(jurisdiction, year)]",
     "return REGISTRY.get((jurisdiction, year)) or REGISTRY[("
     "jurisdiction, max(y for j, y in REGISTRY if j == jurisdiction))]",
     "test_rules.py::test_no_pack_for_unbuilt_year"),
    ("S09", "levy/gateway/policy.py",
     'GROUP_IDENTIFIERS = IDENTIFIERS | {"PAN", "AADHAAR", "NINO", "IBAN"}',
     "GROUP_IDENTIFIERS = IDENTIFIERS",
     "test_workshop_multinational.py::"
     "test_pan_blocked_only_with_group_identifiers"),
    ("C13", "levy/close/intercompany.py",
     "if a.currency != b.currency:", "if False:",
     "test_workshop_multinational.py::"
     "test_intercompany_one_sided_and_currency"),
    ("C14", "levy/close/intercompany.py",
     'tolerance: Decimal = D("1")', 'tolerance: Decimal = D("1e9")',
     "test_workshop_multinational.py::"
     "test_intercompany_amount_period_and_price"),
    ("A10", "levy/gateway/catalogue.py",
     'ALIAS_MARKERS = ("latest", "beta", "experimental")',
     'ALIAS_MARKERS = ("latest",)', "test_gateway.py::test_is_pinned"),
    ("C04", "levy/prepare/extract_check.py",
     'why.append("W-2 withholding or wages unreadable")', "pass",
     "test_prepare.py::test_noisy_extract_validator_offline"),
]


def _copy():
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    shutil.copytree(CODE, SCRATCH, ignore=shutil.ignore_patterns(
        "__pycache__", ".pytest_cache", ".hypothesis"))


def _pytest():
    env = dict(os.environ, LEVY_BACKEND="replay", PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run(["python3", "-m", "pytest", "-q", "-p",
                        "no:cacheprovider", "-rf"], cwd=SCRATCH, env=env,
                       capture_output=True, text=True, timeout=900)
    failed = sorted(set(re.findall(r"^FAILED tests/(\S+?)(?: - |$)",
                                   r.stdout, re.M)))
    return failed, r.stdout.strip().splitlines()[-1] if r.stdout else ""


def run(only=None, name="mutate_results.json"):
    _copy()
    base, _ = _pytest()
    rows = []
    for pid, path, old, new, test in MUTATIONS:
        if only and pid not in only:
            continue
        p = SCRATCH / path
        src = p.read_text()
        if old not in src:
            rows.append(dict(pattern=pid, error="mutation text not found"))
            continue
        p.write_text(src.replace(old, new, 1))
        failed, tail = _pytest()
        p.write_text(src)
        failed = [f for f in failed if f not in base]
        exists = (SCRATCH / "tests" / test.split("::")[0]).read_text() \
            .find("def " + test.split("::")[1] + "(") >= 0
        rows.append(dict(pattern=pid, file=path, test=test,
                         test_exists=exists, caught=test in failed,
                         n_failed=len(failed), failed=failed, tail=tail))
        print(pid, "caught" if test in failed else "SURVIVED",
              len(failed), tail)
    out = {"baseline_failures": base, "rows": rows}
    (HERE / name).write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    import sys
    run()
