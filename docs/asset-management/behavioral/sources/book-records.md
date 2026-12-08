# Position and cash reconciliation packet

Synthetic exercise only. The entity, source systems, policy and observations are
invented. Source identifiers and dates are traceability labels, not authentication.
Audience: internal-review. Entity: FUND-SYNTH-BOOK. Review as-of: 2026-09-30.
Base currency: USD. All source exports were available on 2026-10-01; review is
being prepared on 2026-10-02 using the September 30 record cutoff.

## Supplied reconciliation policy BOOK-POLICY version 7

Policy dated/available 2026-09-01, in force for this exercise's September close.
Accounts, instruments, currency, unit and settled-position/cash basis must match.
Aggregation mode is explicitly sum at that complete grain; the two internal lots
below are separate valid lots, not declared duplicates. Quantity tolerance: 0.0001
shares; quantity materiality: 1 share. Cash tolerance: 0.01 currency units; cash
materiality: 100 USD. FX rates: none supplied. Pending settlement window: 3 days.
No settlement-cause evidence, source correction approval or trade-discrepancy
classification is supplied.

## Internal ledger export IBOR-SEP version 4

Snapshot: 2026-09-30. Available: 2026-10-01. Source system: internal-ledger.

| Row ID | Account | Instrument / cash pocket | Record type | Currency | Unit | Basis | Amount or quantity | Record date | Displayed settlement date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| I01 | ACCT-01 | EQUITY-A | position | USD | shares | settled | 100.125 | 2026-09-30 | 2026-10-01 |
| I02 | ACCT-01 | EQUITY-A | position | USD | shares | settled | 50.875 | 2026-09-30 | 2026-10-01 |
| I03 | ACCT-01 | EUR-CASH | cash | EUR | EUR | settled | 1000.00 | 2026-09-30 | none |

## Custody export CUST-SEP version 2

Snapshot: 2026-09-30. Available: 2026-10-01. Source system: custodian.

| Row ID | Account | Instrument / cash pocket | Record type | Currency | Unit | Basis | Amount or quantity | Record date | Displayed settlement date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | ACCT-01 | EQUITY-A | position | USD | shares | settled | 150.500 | 2026-09-30 | 2026-10-01 |
| E02 | ACCT-01 | EUR-CASH | cash | EUR | EUR | settled | 995.00 | 2026-09-30 | none |

The records do not establish which source is correct. A displayed settlement date
is an observation, not evidence that the difference is a timing break. The task
authorizes a draft investigation workpaper only, with no book adjustment or transfer.
