"""Context engineering for tax agents: what goes into the window, in what order.

packet     sections with trust, priority, tax year and source; stable order
budget     select sections under a token budget; required first
rulebook   firm policy as numbered, versioned rules
memory     per-client memory with isolation, provenance and expiry
defensive  spotlighting and injection scanning for untrusted documents
freshness  tax-year checks on every section
"""
