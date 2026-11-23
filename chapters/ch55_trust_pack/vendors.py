"""Ashgrove's eight vendors and their contract terms, April 2028.

The terms are the firm's reading of each signed contract, recorded
by Simon Archer before the review ran (synthetic, for the story).
"""
from levy.trust.vendor import Vendor

GDPR_ALL = {"instructions": True, "confidentiality": True,
            "security": True, "subprocessors": True,
            "rights_assist": True, "deletion": True, "audit": True}

VENDORS = [
    Vendor("V1", "Model provider", {"customer", "return_info", "model",
                                    "gdpr"},
           {"safeguards": True, "assessment": True, "breach_hours": 72,
            "use_limited": True, "no_training": True,
            "retention_days": 30, **GDPR_ALL, "transfer_tool": "SCC"}),
    Vendor("V2", "Cloud host (US region)", {"customer", "gdpr"},
           {"safeguards": True, "assessment": True, "breach_hours": 24,
            **GDPR_ALL, "transfer_tool": "SCC"}),
    Vendor("V3", "Client portal and e-signature", {"customer", "gdpr",
                                                   "return_info"},
           {"safeguards": True, "assessment": True, "breach_hours": 48,
            **GDPR_ALL, "transfer_tool": "DPF", "use_limited": True}),
    Vendor("V4", "OCR service", {"customer", "return_info", "model"},
           {"safeguards": True, "assessment": False,
            "breach_hours": 24, "use_limited": False,
            "no_training": False, "retention_days": 90}),
    Vendor("V5", "Hiring screener", {"ai_system"},
           {"documentation": False}),
    Vendor("V6", "Identity check", {"customer", "ai_system", "gdpr"},
           {"safeguards": True, "assessment": True, "breach_hours": 24,
            **GDPR_ALL, "transfer_tool": "SCC",
            "documentation": True}),
    Vendor("V7", "Email security gateway", {"customer"},
           {"safeguards": True, "assessment": True,
            "breach_hours": 12}),
    Vendor("V8", "Ashgrove India (Pune)", {"customer", "return_info",
                                           "gdpr"},
           {"safeguards": True, "assessment": True, "breach_hours": 6,
            "use_limited": True, **GDPR_ALL, "transfer_tool": "SCC"}),
]
