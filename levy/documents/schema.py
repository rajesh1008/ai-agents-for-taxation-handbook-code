"""Extraction schemas, one per form and revision year.

A schema says which fields exist, where they live on the form (box label),
their type and whether a return can be prepared without them. The 2026
Form W-2 added box 12 codes TA, TP and TT and split box 14 into 14a and
14b, so a schema is keyed by (form, revision) and never by form alone.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
import re

from levy.core.money import D


class UnknownSchema(KeyError):
    pass


@dataclass(frozen=True)
class FieldSpec:
    name: str
    box: str
    kind: str = "money"          # money | text | tin | date | code | flag
    required: bool = False
    note: str = ""


@dataclass(frozen=True)
class DocSchema:
    form: str
    revision: int
    fields: tuple
    box12_codes: frozenset = field(default_factory=frozenset)

    def spec(self, name: str) -> FieldSpec:
        for f in self.fields:
            if f.name == name:
                return f
        raise KeyError(name)

    @property
    def names(self):
        return [f.name for f in self.fields]

    @property
    def required(self):
        return [f.name for f in self.fields if f.required]


_W2_CORE = (
    FieldSpec("employer_ein", "b", "tin", True),
    FieldSpec("employer_name", "c", "text", True),
    FieldSpec("employee_ssn_last4", "a", "text", True),
    FieldSpec("employee_name", "e", "text", True),
    FieldSpec("wages", "1", "money", True),
    FieldSpec("fed_withholding", "2", "money", True),
    FieldSpec("ss_wages", "3", "money", True),
    FieldSpec("ss_tax", "4", "money", True),
    FieldSpec("medicare_wages", "5", "money", True),
    FieldSpec("medicare_tax", "6", "money", True),
    FieldSpec("box12", "12a-d", "code"),
    FieldSpec("state", "15", "text"),
    FieldSpec("state_wages", "16", "money"),
    FieldSpec("state_withholding", "17", "money"),
    FieldSpec("local_wages", "18", "money"),
    FieldSpec("local_withholding", "19", "money"),
)

# Box 12 codes in the 2025 instructions (subset Levy reads) and 2026 additions.
_CODES_2025 = frozenset("A B C D E F G H J K L M N P Q R S T V W Y Z "
                        "AA BB DD EE FF GG HH II".split())
_CODES_2026 = _CODES_2025 | {"TA", "TP", "TT"}

SCHEMAS = {
    ("W-2", 2025): DocSchema("W-2", 2025, _W2_CORE + (
        FieldSpec("box14", "14", "text", note="free text; 2025 overtime may"
                  " appear here voluntarily (Notice 2025-62)"),), _CODES_2025),
    ("W-2", 2026): DocSchema("W-2", 2026, _W2_CORE + (
        FieldSpec("box14a", "14a", "text"),
        FieldSpec("box14b", "14b", "code",
                  note="Treasury Tipped Occupation Code(s)"),), _CODES_2026),
    ("1099-B", 2025): DocSchema("1099-B", 2025, (
        FieldSpec("payer_tin", "payer TIN", "tin", True),
        FieldSpec("description", "1a", "text", True),
        FieldSpec("date_acquired", "1b", "date"),
        FieldSpec("date_sold", "1c", "date", True),
        FieldSpec("proceeds", "1d", "money", True),
        FieldSpec("cost_basis", "1e", "money",
                  note="blank allowed for noncovered (box 5)"),
        FieldSpec("wash_sale_disallowed", "1g", "money"),
        FieldSpec("term", "2", "code"),
        FieldSpec("fed_withholding", "4", "money"),
        FieldSpec("noncovered", "5", "flag"),
        FieldSpec("basis_reported", "12", "flag"),
    )),
    ("PAYSTUB", 0): DocSchema("PAYSTUB", 0, (
        FieldSpec("employer_name", "header", "text", True),
        FieldSpec("pay_date", "header", "date", True),
        FieldSpec("ytd_gross", "YTD gross", "money", True),
        FieldSpec("ytd_401k", "YTD 401(k)", "money"),
        FieldSpec("ytd_fed", "YTD federal", "money", True),
        FieldSpec("ytd_ss", "YTD social security", "money"),
        FieldSpec("ytd_medicare", "YTD Medicare", "money"),
    )),
}


def schema(form: str, revision: int) -> DocSchema:
    try:
        return SCHEMAS[(form, revision)]
    except KeyError:
        raise UnknownSchema(f"no schema for {form} revision {revision}")


_MONEY = re.compile(r"^-?\$?\s*[\d,]*\.?\d*$")


def coerce(spec: FieldSpec, raw):
    """Turn a raw string into a typed value, or raise ValueError.

    Money must look like money: '1,284.00' is accepted, '1.284,00' and
    '12O4' are refused, because a silent guess is worse than a question.
    """
    if raw is None or raw == "":
        return None
    if spec.kind == "money":
        s = str(raw).strip()
        if not _MONEY.match(s) or s in {"$", "-", "."}:
            raise ValueError(f"{spec.name}: not money: {raw!r}")
        parts = s.replace("$", "").replace(" ", "").split(".")
        if len(parts) == 2 and len(parts[1]) not in (1, 2):
            raise ValueError(f"{spec.name}: odd decimals: {raw!r}")
        int_part = parts[0].lstrip("-")
        if "," in int_part:
            groups = int_part.split(",")
            if any(len(g) != 3 for g in groups[1:]) or not groups[0]:
                raise ValueError(f"{spec.name}: bad grouping: {raw!r}")
        try:
            return D(s.replace("$", "").replace(",", "").replace(" ", ""))
        except (InvalidOperation, ValueError):
            raise ValueError(f"{spec.name}: not money: {raw!r}")
    if spec.kind == "tin":
        s = str(raw).strip()
        if not re.fullmatch(r"\d{2}-\d{7}", s):
            raise ValueError(f"{spec.name}: EIN must be NN-NNNNNNN: {raw!r}")
        return s
    if spec.kind == "flag":
        if isinstance(raw, bool):
            return raw
        return str(raw).strip().lower() in {"x", "true", "yes", "checked", "1"}
    return str(raw).strip()


def check_box12(s: DocSchema, entries) -> list:
    """Problems with box 12 entries [(code, amount)] for this revision."""
    out = []
    for code, _amt in entries or []:
        if code not in s.box12_codes:
            out.append(f"box 12 code {code!r} does not exist on the "
                       f"{s.revision} {s.form}")
    return out
