# Fund component control packet

Synthetic exercise only. All entities, policies and records are invented and
unauthenticated. Audience: internal-review. Fund: FUND-SYNTH-NAV. Base currency:
USD. Requested valuation date: 2026-09-30. Review prepared 2026-10-02 with knowledge
cutoff 2026-10-02. Responsible role: fund accountant. No NAV strike is authorized.

## Control policy NAV-CONTROLS version 4

Dated/available 2026-09-01. The requested component universe is cash, price and
shares only. No complete-fund conclusion is authorized for omitted components.
Use exact requested-date observations and separate share classes and units.
Book is the accounting side. Cash verifier: custodian; price verifier: pricing;
shares verifier: administrator. Tolerances: cash 0.01 USD, price 0.000001 USD per
unit, shares 0.0001 shares. Materiality thresholds for this exercise: cash 100 USD,
price 1 USD per unit, shares 100 shares. No delayed-date substitution is approved.

## Accounting extract BOOK-NAV version 2

Snapshot as-of 2026-09-30; available 2026-10-01. All observation dates below are
2026-09-30. The share register identifier is FUND-UNITS for both share classes.

| Row | Component | Key | Currency | Unit | Share class | Value |
| --- | --- | --- | --- | --- | --- | --- |
| B-CASH | cash | CASH-USD | USD | USD | not applicable | 100.005 |
| B-PRICE | price | SECURITY-A | USD | USD-per-share | not applicable | 55.00 |
| B-SHARES | shares | FUND-UNITS | USD | shares | I | 100000.0000 |

## Custody extract CUST-NAV version 1

Snapshot/observation date 2026-09-30; available 2026-10-01.

| Row | Component | Key | Currency | Unit | Value |
| --- | --- | --- | --- | --- | --- |
| C-CASH | cash | CASH-USD | USD | USD | 100.000 |

## Price file PRICE-NAV version 1

Snapshot/observation date 2026-09-29; available 2026-09-30. No September 30 price
observation or substitute approval is supplied.

| Row | Component | Key | Currency | Unit | Value |
| --- | --- | --- | --- | --- | --- |
| P-PRICE | price | SECURITY-A | USD | USD-per-share | 55.00 |

## Transfer-agent extract TA-NAV version 1

Snapshot/observation date 2026-09-30; available 2026-10-01.

| Row | Component | Key | Currency | Unit | Share class | Value |
| --- | --- | --- | --- | --- | --- | --- |
| T-SHARES | shares | FUND-UNITS | USD | shares | R | 100000.0000 |

No records support changing a price date, changing a share class, choosing a value,
asserting a corrected NAV or selecting an accounting entry.
