"""Tax tables and worksheets as tools (Chapter 35).

The model chooses a tool and its arguments; the engine computes. Every
argument is required, including the year: a tool that defaults the
year is how YEAR errors get in.
"""
from decimal import Decimal, InvalidOperation

from levy.core.money import D
from levy.rules.packs.us_federal import YEARS, qdcg_tax, regular_tax

STATUSES = ("single", "mfj", "mfs", "hoh")

# The first schema (Experiment 2, v1) named the arguments and nothing
# more. The model sent "married filing jointly" and the tool refused.
SCHEMAS_V1 = {
    "tax_from_table": {
        "description": "Regular income tax on Form 1040 line 16 (Tax "
                       "Table below $100,000, schedule above).",
        "required": ["year", "status", "taxable_income"],
    },
    "qdcg_worksheet": {
        "description": "Qualified Dividends and Capital Gain Tax "
                       "Worksheet result for line 16.",
        "required": ["year", "status", "taxable_income",
                     "qualified_dividends", "net_capital_gain"],
    },
}


_MONEY = {"type": "string", "pattern": "^[0-9]+$"}
_COMMON = {
    "year": {"type": "integer", "enum": sorted(YEARS)},
    "status": {"type": "string", "enum": list(STATUSES),
               "description": "single, mfj (married filing jointly), "
                              "mfs (married filing separately), hoh "
                              "(head of household)"},
    "taxable_income": _MONEY,
}
SCHEMAS = {
    "tax_from_table": {**SCHEMAS_V1["tax_from_table"],
                       "properties": dict(_COMMON)},
    "qdcg_worksheet": {**SCHEMAS_V1["qdcg_worksheet"],
                       "properties": {**_COMMON,
                                      "qualified_dividends": _MONEY,
                                      "net_capital_gain": _MONEY}},
}


class ToolError(ValueError):
    pass


def _p(year, key):
    v = YEARS[year][key]
    return getattr(v, "value", v)


def _money(args, k):
    v = args.get(k)
    if isinstance(v, float):
        raise ToolError(f"{k}: send money as a string or integer")
    try:
        d = D(v)
    except (InvalidOperation, TypeError):
        raise ToolError(f"{k}: not an amount: {v!r}")
    if d < 0:
        raise ToolError(f"{k}: negative")
    return d


def call(name, args):
    if name not in SCHEMAS:
        raise ToolError(f"unknown tool {name!r}")
    missing = [k for k in SCHEMAS[name]["required"] if k not in args]
    if missing:
        raise ToolError(f"missing {missing}")
    year, status = args["year"], args["status"]
    if year not in YEARS:
        raise ToolError(f"no rule pack for {year!r}")
    if status not in STATUSES:
        raise ToolError(f"status {status!r}")
    ti = _money(args, "taxable_income")
    br = _p(year, "brackets")[status]
    limit = _p(year, "table_limit")
    if name == "tax_from_table":
        return regular_tax(ti, br, limit)
    return qdcg_tax(ti, _money(args, "qualified_dividends"),
                    _money(args, "net_capital_gain"), br,
                    _p(year, "cg")[status], limit)
