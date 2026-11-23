"""TY2026 return review: diagnostics, variance, opportunities, memo."""
from .diagnostics import diagnose, Flag, Severity
from .variance import prior_year_variance
from .opportunities import scan_opportunities
from .tieout import tie_out
from .provenance import seal, verify_seal, facts_digest
from .memo import ReviewMemo, Point, build_memo, check_memo

__all__ = ["diagnose", "Flag", "Severity", "prior_year_variance",
           "scan_opportunities", "ReviewMemo", "Point", "build_memo",
           "check_memo", "tie_out", "seal", "verify_seal", "facts_digest"]
