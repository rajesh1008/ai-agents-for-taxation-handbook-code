# Information security report, 1 April 2027 to 31 March 2028
Prepared by Simon Archer, Qualified Individual, for the partners (16 CFR 314.4(i)).

## Overall status and compliance
- 21 controls mapped; Safeguards elements not covered by a control in place: d2.
- Consumers whose information we maintain: 10,445. The small-firm exceptions in 314.6 do not apply.

## Risk assessment
- Threat model reviewed 28 January 2028 (Chapter 44).

## Risk management and control decisions
- WISP rewritten February 2028: 2025 plan showed 21 drift items, 2028 plan 0.
- Agent credentials: host binding and short grants approved in writing as reasonably equivalent to MFA.

## Service provider arrangements
- Model provider under contract; disclosures checked against consents (Chapters 23 and 51) and masking (Chapter 45).

## Results of testing
- Access review: 21 exceptions on 420 grants, by kind {'no MFA': 8, 'leaver still active': 1, 'revoked late': 5, 'grant for unknown person': 1, 'agent without current owner': 4, 'agent without approved equivalent': 2}.
- Disposal: 1,740 former clients' files past basis and past two years.

## Security events and responses
- Events and responses as recorded in the incident evidence log (Chapter 50).

## Recommendations for changes
- Close element d2: commission the penetration test and six-monthly scans.
- Write retention periods for the model cache, vector index, gateway log, shadow log and Pune viewer cache before the first records pass two years.
