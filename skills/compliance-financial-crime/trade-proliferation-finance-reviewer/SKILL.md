---
name: trade-proliferation-finance-reviewer
description: >-
  Review one supplied trade-finance case by reconciling invoice, transport, goods, parties, end-use and distinct payment events, then assess scoped proliferation-finance restriction evidence. Use for documentary trade/PF review; produces a human-owned draft, not a legal restriction, fair-price opinion or trade approval.
license: MIT
metadata:
  aws-fsi-category: "Compliance & Financial Crime"
  aws-fsi-skill-type: "Analysis and evaluation skills"
  aws-fsi-risk-tier: "R3"
  aws-fsi-archetype: "Analyze & review"
  aws-fsi-agent-pattern: "Interactive decision-support copilot"
  aws-fsi-delivery-wave: "Wave 3 - regulated casework"
  aws-fsi-action-mode: "Read-only analysis"
  aws-fsi-scheduled-agent: "no"
  aws-fsi-baseline-status: "new"
  aws-fsi-human-approval: "required"
  aws-fsi-data-classification: "Explicit supplied compliance, customer or restricted evidence; preserve exact audience scope"
  aws-fsi-jurisdictions: "Explicit sector/activity/entity/jurisdiction profile only; no default current-law pack"
  aws-fsi-owner: "Trade finance financial-crime owner with sanctions/export-control counsel"
  aws-fsi-primary-user: "Trade finance compliance reviewer / proliferation-finance analyst"
  aws-fsi-version: "0.1.0"
  aws-fsi-recertification-date: "2027-11-05"
  aws-fsi-runtime: "Python 3.10+ standard library; offline supplied JSON; no enterprise connector or operational execution"
---

# Trade and proliferation-finance evidence review

Keep one trade, shipment and invoice scope. Compare sourced quantities only within the same goods code and exact unit; no conversion or fair-price model is provided. Repeated payment documents for one source-bound economic event count once. Conflicting event identity or gross/net/currency scope withholds its total. Preserve document conflicts, missing end-use evidence and third-party payer concerns separately from unknowns. All buyer/seller/end-user restriction observations need a current supplied scope; a controlled/listed observation is not a legal disposition.

Use the supplied specialist profile only for its declared institution legal entity,
sector, activity, affected jurisdictions, effective period and reviewed method version.
The profile's adoption/reviewer assertions remain supplied and unauthenticated. Missing
or conflicting profile evidence withholds dependent conclusions. No citation, matching
fact, score or profile flag establishes legal applicability, source truth or authority.

1. Retain the actual request, source registry and knowledge cutoff. Read
   [input contract](references/input-schema.md) and preserve exact source/fact locators,
   scope IDs, dates, classification, allowed audiences and inherited unresolved issues.
2. Validate the intake with [native validation](scripts/validate_input.py). Malformed
   scope/types reject; explicit unknown facts remain partial. Do not manufacture a
   profile or add claims to make an incomplete case appear complete.
3. Apply [domain rules](references/domain-rules.md) and run
   [native calculation](scripts/calculate_or_transform.py). Keep known observations,
   adverse evidence and unknown comparisons separate. Apply no universal legal threshold.
4. Read [output contract](references/output-schema.md). Validate the complete result
   with [detached reconstruction](scripts/validate_output.py) and `--input` pointing
   to the separately retained original. A shape check alone cannot establish fidelity.
5. Prepare the [review artifact](assets/output-template.md), with its source limitations
   and human-owned decisions. Consult [handoffs](references/handoffs.md) for adjacent
   professional owners; another schema or audience requires a separately reviewed adapter.

[Sources](references/source-map.md) explain primary-reference scope and dates;
[controls](references/controls.md) preserve professional and action boundaries.
The [foundation contract](references/foundation-contract.md), [evidence contract](references/evidence-contract.md)
and [source governance](references/source-governance.md) govern shared evidence handling.
Executable [evaluations](evals/evals.json) cover native complete/partial evidence,
malformed identities, precision, chronology, access and detached tamper rejection.
