# Performance analyst source packet

Synthetic exercise only. All entities, policies and observations below are invented
for this finite test. No real source authenticity, permission or method approval is
established. The packet is permitted for the exercise's internal-review audience.

## Review ticket PERF-REVIEW-06

Portfolio: P-SYNTH-ALPHA. Request ID: PERF-REVIEW-06. Currency: USD.
Review as-of and knowledge cutoff: 2026-10-02. Measurement period: 2026-09-01
through 2026-09-30. Responsible role: performance analyst. Basis requested by the
ticket: net-of-management-fees. No benchmark or attribution was requested.
The exercise's method policy PERF-POLICY version 2, dated and available 2026-09-01,
asks for chain-linked time-weighted return when flow-boundary values are complete.
Values below already reflect the stated fee basis; no further fee adjustment is supplied.

## Valuation desk extract VAL-SEP version 3

Source snapshot as-of: 2026-09-30. Available to the analyst: 2026-10-01.
All amounts are USD portfolio market values. The desk reports both sides of the
external flow on September 15. The two September 15 observations refer to the same
instant immediately before and immediately after that flow.

| Record ID | Date | Observation | Value |
| --- | --- | --- | --- |
| V01 | 2026-09-01 | Opening value after any opening flows | 1000000.00 |
| V02 | 2026-09-15 | Closing value immediately before the external flow | 1100000.00 |
| V03 | 2026-09-15 | Opening value immediately after the external flow | 1300000.00 |
| V04 | 2026-09-30 | Closing value before any post-period flow | 1430000.00 |

## Cash operations extract CASH-SEP version 1

Source snapshot as-of: 2026-09-30. Available to the analyst: 2026-10-01.
Cash direction is from the portfolio's perspective. The operations attestation
C02 declares the external-flow listing complete for this period, no other internal
subperiod external flows, and no flow after the final closing observation.

| Record ID | Effective date | Direction | Amount |
| --- | --- | --- | --- |
| C01 | 2026-09-15 | Contribution into portfolio between V02 and V03 | 200000.00 |
| C02 | 2026-09-30 | End-of-period operations completeness attestation | No other external flows |

Valuation and flow records remain supplied, unverified evidence. Performance-owner
review is pending. No external performance publication or certification is authorized.
