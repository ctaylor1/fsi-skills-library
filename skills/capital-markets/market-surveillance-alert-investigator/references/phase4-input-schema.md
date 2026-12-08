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
| episode_id | text |
| alert_id | text |
| triage_case_id | text |
| escalated_by | text |
| escalation_received_on | date |
| jurisdictions | list |
| account_id | text |
| instrument_id | text |
| venue_id | text |
| session_id | text |
| session_open | stamp |
| session_close | stamp |
| period_from | stamp |
| period_to | stamp |
| quantity_unit | text |
| expected_event_ids | list |
| extract_complete | bool |
| order_stream_complete | bool |
| trade_stream_complete | bool |
| message_stream_complete | bool |
| hypotheses_reviewed | bool |

## data.market_context

| Field | Type |
| --- | --- |
| instrument_id | text |
| venue_id | text |
| session_id | text |
| period_from | stamp |
| period_to | stamp |
| quantity_unit | text |
| total_market_volume | decimal |
| coverage_complete | bool |

## data.criteria

| Field | Type |
| --- | --- |
| cancel_proportion_threshold | decimal |
| direction | text |
| criterion_owner | text |
| method_ref | text |
| method_version | text |

## data.orders

| Field | Type |
| --- | --- |
| event_id | text |
| order_id | text |
| occurred_at | stamp |
| sequence | int |
| account_id | text |
| instrument_id | text |
| venue_id | text |
| session_id | text |
| action | text |
| side | text |
| quantity | decimal |
| quantity_unit | text |

## data.trades

| Field | Type |
| --- | --- |
| event_id | text |
| trade_id | text |
| order_id | text |
| occurred_at | stamp |
| account_id | text |
| instrument_id | text |
| venue_id | text |
| session_id | text |
| side | text |
| quantity | decimal |
| quantity_unit | text |
| price | decimal |
| currency | text |

## data.messages

| Field | Type |
| --- | --- |
| event_id | text |
| message_id | text |
| occurred_at | stamp |
| account_id | text |
| instrument_id | text |
| venue_id | text |
| session_id | text |
| linked_order_ids | list |
| proposition | text |
| supplied_interpretation | text |

## data.hypotheses

| Field | Type |
| --- | --- |
| hypothesis_id | text |
| episode_id | text |
| proposition | text |
| support_event_ids | list |
| counter_event_ids | list |
| alternative_explanation | text |
| reviewer_judgment | text |
