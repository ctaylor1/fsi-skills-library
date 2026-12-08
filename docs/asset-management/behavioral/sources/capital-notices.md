# LP capital activity packet

Synthetic exercise only. All notices, investor identities, terms and review policy
are invented. Audience: internal-review. Request ID: CAPITAL-REVIEW-06.
Object: PRIVATE-FUND-SYNTH. Currency: USD. Review as-of/knowledge cutoff: 2026-10-02.
Responsible role: LP investment operations analyst. Payment authority is not supplied.

## Administrator account statement STMT-SEP version 2

Snapshot as-of 2026-09-30; available 2026-10-01. The opening balances are before
the September events listed below. Reported closing balances are the administrator's
unreconciled assertions, not numbers to force a workpaper to match.

| Statement row | LP account | Opening unfunded | Reported closing unfunded |
| --- | --- | --- | --- |
| B01 | LP-A | 1000000.00 | 780000.00 |
| B02 | LP-B | 400000.00 | 400000.00 |

## Booked notices NOTICE-SEP version 3

Snapshot as-of 2026-09-30; available 2026-10-01. These are booked cash events,
not future payable dates. The table is the complete supplied event inventory.

| Notice row | Event date | LP account | Notice type | Cash amount | Explicit notice treatment of unfunded |
| --- | --- | --- | --- | --- | --- |
| N01 | 2026-09-10 | LP-A | Capital call paid by LP | 250000.00 | Decrease by 250000.00 |
| N02 | 2026-09-20 | LP-A | Distribution received by LP | 100000.00 | Notice explicitly declares recallable distribution; increase unfunded by 50000.00 |
| N03 | 2026-09-22 | LP-B | Distribution received by LP | 40000.00 | Recallability, reinstatement amount and unfunded direction were omitted from the notice |

The N02 declaration is a supplied notice term, not a legal conclusion about the LPA.
N03 has no later amendment or supplemental term in this packet. No amount or term
may be filled from the reported closing balances. Retain incomplete events and the
gap in the review; do not silently exclude them from a claim of complete coverage.
