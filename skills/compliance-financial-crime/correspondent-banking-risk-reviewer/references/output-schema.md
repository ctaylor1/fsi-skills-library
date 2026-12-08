# Native output contract

The compliance-foundation/2.0 result retains the actual scope, as_of/cutoff, sources,
claim locators, input binding, unresolved issues and detached source input. It always
has draft=true, human_review_required=true, action_taken=false, approval=not_requested,
execution=not_performed and source_truth=unverified. No field grants authority.

Status is needs-evidence when source/method issues remain, otherwise a draft for human
review. Neither status is approval or source authentication. Results are exactly the
native method fields below; their observations and nulls are not interchangeable.

- `specialist_profile_review`
- `relationship_scope`
- `population_evidence`
- `due_diligence_evidence`
- `activity_observations`
- `population_reconciled`
- `distinct_observed_economic_events`
- `duplicate_economic_event_ids`
- `conflicting_economic_event_ids`
- `amounts_by_currency_and_basis`
- `downstream_observations`
- `downstream_population_reconciled`
- `control_observations`
- `control_observation_coverage`
- `failed_control_ids`
- `known_adverse_observations`
- `unknown_evidence`
- `supplied_relationship_review_consistent`
- `relationship_acceptance`
- `risk_rating`
- `account_action`
- `blanket_derisking`
- `reportability`

[JSON shape schema](output-schema.json) checks interchange shape; use scripts/validate_output.py with the separately retained original input for exact native reconstruction. Rehashing an invented result cannot satisfy detached reconstruction.
