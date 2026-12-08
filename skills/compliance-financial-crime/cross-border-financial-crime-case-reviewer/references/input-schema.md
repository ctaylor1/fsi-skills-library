# Native input schema

Use compliance-foundation/2.0 request_id/object_id/object_type/as_of/knowledge_cutoff/workflow/data/sources.
Market mode additionally requires mode=source_bound; cross-border has no mode key.
The workflow context additionally declares sector and activity. Each field below is
a value/source_refs/fact_ids claim; all listed fields are required, explicit null is
valid partial evidence, malformed types reject. List rows add a distinct record_id.
Dates use real YYYY-MM-DD; timestamps include seconds and explicit Z/offset.
Decimal fields are nonnegative plain decimal strings.

The specialist profile has exactly sixteen claim fields: profile_id, version, sector,
activity, jurisdictions (distinct list), legal_entity_id, effective_from, effective_to,
reviewed_on, review_owner, authority_scope, method_ref, method_version, adopted,
applicability_reviewed and conflicts_resolved. Each is an exact value/source_refs/fact_ids
object. Context sector/activity and home legal entity/jurisdiction must match; every
actual affected jurisdiction needs coverage. Dates and source provenance must support
the assessment and cutoff. All three supplied review flags must be true before dependent
comparisons. This checks supplied consistency, not legal applicability, actual adoption,
reviewer appointment, authentic source truth or professional acceptance.

## data.scope

| Field | Type |
| --- | --- |
| case_id | text |
| period_from | date |
| period_to | date |
| jurisdictions | list |
| participating_entities | list |
| expected_event_keys | list |
| extract_complete | bool |
| population_unit | text |
| aggregation_basis | text |
| additivity_reviewed | bool |

## data.entities

| Field | Type |
| --- | --- |
| entity_id | text |
| jurisdiction | text |
| role | text |
| identity_confirmed | bool |
| mandate_scope | text |
| lawful_access | bool |
| local_restriction | bool |
| conflict_reviewed | bool |
| request_owner | text |

## data.events

| Field | Type |
| --- | --- |
| event_namespace | text |
| economic_event_id | text |
| from_entity | text |
| to_entity | text |
| occurred_at | stamp |
| amount | decimal |
| currency | text |
| accounting_basis | text |
| event_type | text |
| jurisdictions | list |

## data.hypotheses

| Field | Type |
| --- | --- |
| hypothesis_id | text |
| case_id | text |
| proposition | text |
| support_event_keys | list |
| counter_event_keys | list |
| alternative_explanation | text |
| reviewer_judgment | text |

## data.requests

| Field | Type |
| --- | --- |
| request_id | text |
| from_entity | text |
| to_entity | text |
| purpose | text |
| requested_fields | list |
| minimum_necessary_fields | list |
| recipient_role | text |
| permission_reviewed | bool |
| conflicts_resolved | bool |
| contains_sar_or_existence | bool |
| local_restriction | bool |
| retention_owner | text |
