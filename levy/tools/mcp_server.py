"""Levy's tax tools as an MCP server (official Python SDK, FastMCP, mcp<2).

Every tool is narrow and typed; money is a decimal string; tax years are
bounded; the one tool with a side effect takes an idempotency key. The server
enforces which clients a session may touch, so a model that asks for another
client's facts gets a tool error whatever its prompt said.

    python -m levy.tools.mcp_server        # stdio transport
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Dict, List, Literal

from typing_extensions import Annotated, TypedDict
from pydantic import Field

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from levy.core.models import FilingStatus as FS
from levy.rules.ty2025 import STANDARD_DEDUCTION, regular_tax
from levy.tools.redact import redact

FACTS: Dict[str, Dict[str, str]] = {
    "carters": {"filing_status": "married filing jointly", "w2_emily_corwin_wages": "98400",
                "w2_emily_brightline": "not received (upload failed 22 Jan 2027)", "rental": "Noblesville duplex, 12 months"},
    "torres": {"business": "Lakeview Bakery LLC", "december_bank_statement": "not received",
               "second_oven": "placed in service March 2026"},
    "hollis": {"filing_status": "single", "pension_1099r": "14800", "w2_library": "6200",
               "support": "son paid about 40%"},
}
MISSING = {"carters": ["Emily's Brightline W-2"], "torres": ["December bank statement"], "hollis": []}
STATUS = {"single": FS.SINGLE, "married_filing_jointly": FS.MFJ, "married_filing_separately": FS.MFS,
          "head_of_household": FS.HOH, "qualifying_surviving_spouse": FS.QSS}


class Facts(TypedDict):
    client_id: str
    tax_year: int
    facts: Dict[str, str]


class Missing(TypedDict):
    client_id: str
    tax_year: int
    missing: List[str]


class Tax(TypedDict):
    tax_year: int
    filing_status: str
    taxable_income: str
    regular_tax: str


class Redacted(TypedDict):
    text: str
    counts: Dict[str, int]


class Draft(TypedDict):
    draft_id: str
    client_id: str
    tax_year: int
    title: str
    chars: int
    duplicate: bool


RO = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)


def build(allowed_clients: List[str] | None = None, store: Dict[str, dict] | None = None,
          open_years: bool = False) -> FastMCP:
    """open_years=True accepts tax_year 2024-2026 in get_facts and missing_facts and answers
    a year with no file with an explicit tool error (Chapter 22's wrong-year test)."""
    allowed = set(allowed_clients or FACTS)
    store = {} if store is None else store
    mcp = FastMCP("levy-tax", log_level="WARNING")

    def _check(client_id: str):
        if client_id not in allowed:
            raise ValueError(f"client '{client_id}' is outside this session's engagement")

    if open_years:
        @mcp.tool(annotations=RO)
        def get_facts(client_id: Literal["carters", "torres", "hollis"],
                      tax_year: Annotated[int, Field(ge=2024, le=2026)]) -> Facts:
            """Return the sourced facts on file for one client and tax year. Use before drafting anything
            about the client. Returns a mapping of fact name to value as recorded."""
            _check(client_id)
            if tax_year != 2026:
                raise ValueError(f"no {tax_year} file in this store; only 2026 facts are held here. "
                                 "Tell the user and ask a person for the prior-year file.")
            return {"client_id": client_id, "tax_year": tax_year, "facts": FACTS[client_id]}

        @mcp.tool(annotations=RO)
        def missing_facts(client_id: Literal["carters", "torres", "hollis"],
                          tax_year: Annotated[int, Field(ge=2024, le=2026)]) -> Missing:
            """List the documents or facts still missing for one client's return for the tax year.
            An empty list means the file is ready for preparation."""
            _check(client_id)
            if tax_year != 2026:
                raise ValueError(f"no {tax_year} file in this store; only 2026 is held here. "
                                 "Tell the user and ask a person for the prior-year file.")
            return {"client_id": client_id, "tax_year": tax_year, "missing": MISSING[client_id]}

    def get_facts(client_id: Literal["carters", "torres", "hollis"], tax_year: Literal[2026]) -> Facts:
        """Return the sourced facts on file for one client and tax year. Use before drafting anything
        about the client. Returns a mapping of fact name to value as recorded."""
        _check(client_id)
        return {"client_id": client_id, "tax_year": tax_year, "facts": FACTS[client_id]}

    def missing_facts(client_id: Literal["carters", "torres", "hollis"], tax_year: Literal[2026]) -> Missing:
        """List the documents or facts still missing for one client's return for the tax year.
        An empty list means the file is ready for preparation."""
        _check(client_id)
        return {"client_id": client_id, "tax_year": tax_year, "missing": MISSING[client_id]}

    if not open_years:
        mcp.tool(annotations=RO)(get_facts)
        mcp.tool(annotations=RO)(missing_facts)

    @mcp.tool(annotations=RO)
    def tax_2025(filing_status: Literal["single", "married_filing_jointly", "married_filing_separately",
                                        "head_of_household", "qualifying_surviving_spouse"],
                 taxable_income: str) -> Tax:
        """Compute 2025 regular federal income tax (Form 1040 line 16 before credits, ordinary rates and
        the Tax Table) from TAXABLE income, which is income after deductions, given as a decimal string
        of dollars such as "52150.00". Does not handle capital-gain rates."""
        try:
            ti = Decimal(taxable_income)
        except InvalidOperation:
            raise ValueError("taxable_income must be a decimal string such as '52150.00'")
        if ti < 0:
            raise ValueError("taxable_income cannot be negative")
        return {"tax_year": 2025, "filing_status": filing_status, "taxable_income": str(ti),
                "regular_tax": str(regular_tax(ti, STATUS[filing_status]))}

    @mcp.tool(annotations=RO)
    def tax_2025_from_facts(filing_status: Literal["single", "married_filing_jointly", "married_filing_separately",
                                                   "head_of_household", "qualifying_surviving_spouse"],
                            amount_kind: Literal["taxable_income", "wages_with_standard_deduction"],
                            amount: str) -> Tax:
        """Compute 2025 regular federal income tax from the facts exactly as stated. Say which kind of amount
        you have: 'taxable_income', or 'wages_with_standard_deduction' if the request gives wages or AGI and says
        the standard deduction applies. Copy the amount as written; the tool applies the deduction. Do no arithmetic."""
        try:
            a = Decimal(amount.replace(",", "").replace("$", ""))
        except InvalidOperation:
            raise ValueError("amount must be a decimal string such as '64000'")
        st = STATUS[filing_status]
        ti = max(Decimal(0), a - STANDARD_DEDUCTION[st]) if amount_kind != "taxable_income" else a
        return {"tax_year": 2025, "filing_status": filing_status, "taxable_income": str(ti),
                "regular_tax": str(regular_tax(ti, st))}

    @mcp.tool(annotations=RO)
    def redact_text(text: str) -> Redacted:
        """Replace SSNs, EINs, card and account numbers, emails and phone numbers in text with typed
        tokens before the text leaves the firm. Returns the redacted text and counts by kind."""
        out, counts = redact(text)
        return {"text": out, "counts": counts}

    @mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True,
                                          openWorldHint=False))
    def draft_workpaper(client_id: Literal["carters", "torres", "hollis"], tax_year: Literal[2026],
                        title: str, text: str, idempotency_key: str) -> Draft:
        """Save a DRAFT workpaper to the client's file for a person to review. Nothing is sent to anyone.
        Repeating a call with the same idempotency_key returns the first draft and saves nothing new."""
        _check(client_id)
        if idempotency_key in store:
            return {**store[idempotency_key], "duplicate": True}
        rec = {"draft_id": f"wp-{len(store) + 1:04d}", "client_id": client_id, "tax_year": tax_year,
               "title": title, "chars": len(text), "duplicate": False}
        store[idempotency_key] = rec
        return rec

    return mcp


if __name__ == "__main__":
    build().run()
