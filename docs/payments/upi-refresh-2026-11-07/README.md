# UPI public-source refresh — 2026-11-07

The public-source retrieval gap recorded in the November 6 Payments review is
closed. NPCI's live pages were rendered and read, and the existing IN-UPI profile
now has a November 7 observation date and December 7 maintenance deadline.
All **21 canonical Payments profiles are within their review windows as of
November 7**. This is public-reference maintenance, not institutional source
authentication, professional acceptance or deployment approval.

## Source findings and limits

The [source review](source-review.json) records the inspected pages and access
limits. The current [product overview](https://www.npci.org.in/product/upi) and
[FAQ](https://www.npci.org.in/faqs/upi) describe bank-account payments,
round-the-clock availability, merchant acquiring arrangements and merchant QR
information. The FAQ was reached through current operator navigation; relevant
customer and merchant answers were expanded and read. Plain-text retrieval still
returned JavaScript shells, so old search copies were not used to establish freshness.

The [circular index](https://www.npci.org.in/circulars/upi) was read as an index,
including FY 2026-27 entries. Individual circular contents, effective dates and
bank-only materials were not accepted as reviewed rules. The separate settlement
document listed by the operator could not be read: direct retrieval returned
HTTP 403. No settlement timetable or finality rule was adopted from it.

The live overview and FAQ displayed no formal version, publication date or
universal effective date. Observation dates are recorded as observations. Current
institution rule packs, participant access, applicable limits and case-specific
source evidence still require authorized review.

## Change and historical preservation

IN-UPI profile version `2026-11-07.1` replaces stale source pointers and retains
the complete September profile under history. The regional registry resource
version advances to `1.1.1`; no repository release version changes. The canonical
profile and the bank-payment and cross-border planning bundles match.

Domestic INR consumer/business credit-push scope, accountable owner requirements,
settlement distinctions and evidence gates are unchanged. Collect, mandates,
credit products and international-link adapters are not added. The Pix and Interac
profiles are unchanged.

The historical November 6 cases are replayed with byte-identical inputs and retain
their original outputs, including the then-overdue public-profile gap. Explicit
November 7 copies remove only that gap and still need native case evidence.
September selection, December expiry, unsupported international/collect use and
currency restrictions remain covered. The earlier acceptance packet and phase
evidence remain unchanged.

## Executed validation

| Check | Result |
| --- | --- |
| Eight refresh regression cases | 24 native CLI calls; 66/66 assertions pass |
| Two affected package self-checks | 27/27 commands pass |
| Phase 4 integration and source-history suites | 19/19 test methods pass |
| Structure | Two packages; zero errors or warnings |
| Foundation, contracts and handoff checks | Zero errors; contract bundles verified across 39 packages |
| Strict source inventory on 2026-11-07 | 21 within review window; zero overdue profiles |
| Source binding | 103 source files unchanged during validation |
| Historical evidence preservation | 2,658 existing files unchanged |

These are deterministic regression/replay results, not new independent model
evaluations or qualified human reviews. An initial runner attempt overwrote its
own temporary inputs with validator output. That attempt and its correction are
retained separately; only the corrected run is counted above.

The [evidence archive](evidence.zip) contains exact case inputs/outputs, commands,
logs, runner, environment versions, baseline/source manifests and an internal
member-hash manifest. [Verification](verification.json) records independent
archive readback and final source checks. Hashes establish byte consistency,
not source truth or acceptance authority.

To repeat the main checks from the repository root with the recorded dependencies:

```sh
python3 -B tools/run_selftests.py skills/payments/bank-payment-workflow-designer skills/payments/cross-border-payment-designer
python3 -B -m unittest discover -s tools -p 'test_payments_phase4.py'
python3 -B -m unittest discover -s tools -p 'test_payments_source_history.py'
python3 -B tools/sync_payment_foundation.py --check
python3 -B tools/sync_payment_contract.py --check
python3 -B tools/check_payment_handoffs.py
python3 -B tools/check_payment_sources.py --as-of 2026-11-07 --require-current
```

The archived case runner retains the original execution paths. Reproduction in a
different checkout requires explicitly adapting those paths and recording new
source hashes; extraction alone does not recreate that environment.

## Remaining acceptance

The [current sign-off checklist](../ACCEPTANCE-SIGNOFFS.md) identifies the decisions
and inputs still needed. Start with the first-release workflows/countries and
named reviewers. The November 6 packet remains a dated historical record; this
follow-up supersedes only its open public UPI retrieval item.

Work remains on `feature/financial-services-expansion`. No main merge, publication,
financial execution or Insurance change is included.
