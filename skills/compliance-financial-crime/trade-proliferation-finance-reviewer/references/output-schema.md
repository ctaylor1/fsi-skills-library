# Native output contract

The compliance-foundation/2.0 result retains the actual scope, as_of/cutoff, sources,
claim locators, input binding, unresolved issues and detached source input. It always
has draft=true, human_review_required=true, action_taken=false, approval=not_requested,
execution=not_performed and source_truth=unverified. No field grants authority.

Status is needs-evidence when source/method issues remain, otherwise a draft for human
review. Neither status is approval or source authentication. Results are exactly the
native method fields below; their observations and nulls are not interchangeable.

- `specialist_profile_review`
- `trade_scope`
- `review_evidence`
- `documents`
- `document_population_reconciled`
- `missing_required_document_kinds`
- `known_document_conflicts`
- `quantity_comparisons`
- `authoritative_invoice_amount`
- `authoritative_invoice_quantity`
- `payments`
- `duplicate_payment_event_ids`
- `conflicting_payment_event_ids`
- `distinct_payment_event_count`
- `payment_population_reconciled`
- `reconciled_gross_payment_total`
- `currency`
- `gross_payment_matches_invoice`
- `restriction_observations`
- `scoped_adverse_restriction_ids`
- `supplied_profile_review_consistent`
- `material_blockers`
- `trade_execution`
- `restriction_decision`
- `crime_determination`

[JSON shape schema](output-schema.json) checks interchange shape; use scripts/validate_output.py with the separately retained original input for exact native reconstruction. Rehashing an invented result cannot satisfy detached reconstruction.
