"""Synthetic subjects and flows for Chapter 53.

Ashgrove's 4,300 individual clients by residence (US citizens abroad
included), the share of them routed through the Pune viewer, and
three client-entity populations processed for Northbridge: Northbridge
India's payroll (processed in Pune for an Indian controller), the five
Northbridge GmbH engineers seconded to Pune in September 2026 (Chapter
12), and Northbridge UK employees in a share-plan filing. Ashgrove's
own Pune staff complete the set. All counts are synthetic.
"""
from levy.privacy.regimes import Flow

CLIENTS = {"US-IN": 3620, "US-OH": 210, "US-IL": 190, "US-MI": 120,
           "US-CA": 74, "DE": 21, "FR": 6, "NL": 5, "IE": 6, "GB": 9,
           "IN": 3, "US-FL": 36}
PUNE_SHARE = 0.24


def flows():
    out = {}
    for res, n in CLIENTS.items():
        pune = round(n * PUNE_SHARE)
        out[Flow("client", res, "ashgrove", "US", "US", "return")] = n
        if pune:
            out[Flow("client", res, "ashgrove", "US", "IN",
                     "return")] = pune
    out[Flow("client_employee", "IN", "northbridge_india", "IN", "IN",
             "payroll")] = 412
    out[Flow("client_employee", "DE", "northbridge_gmbh", "DE", "IN",
             "payroll")] = 5
    out[Flow("client_employee", "DE", "northbridge_gmbh", "DE", "US",
             "payroll")] = 5
    out[Flow("client_employee", "GB", "northbridge_uk", "GB", "US",
             "payroll")] = 38
    out[Flow("staff", "IN", "ashgrove", "US", "IN", "contact")] = 18
    return out
