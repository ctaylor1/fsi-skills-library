# Native input contract

Top level is exactly request_id, object_id, object_type, as_of, knowledge_cutoff,
workflow, data and sources. object_type is `correspondent_banking_review`. Native subject
identity must match its domain scope. Use the unchanged compliance-foundation/2.0
workflow/source format; add explicit context.sector and context.activity. Sources retain
unique versions, dates, classification, permitted audiences and globally unique
fact_id/value/excerpt records. The requested domain activity is `correspondent-banking`;
no jurisdiction or source access is inferred.

Every domain value uses exactly `{"value": ..., "source_refs": [...], "fact_ids": [...]}`.
The fact values must exactly support the claim. Explicit null or empty locators mean
unknown and withhold dependent use; incompatible known types reject. Monetary and
quantity values are plain decimal strings, not JSON fractional numbers or exponents.
Repeated documents for one source-bound economic event never create extra activity.

## profile

Exactly these sourced fields are required: profile_id, version, sector, activity, jurisdictions, legal_entity_id, effective_from, effective_to, reviewed_on, review_owner, authority_scope, method_ref, method_version, adopted, applicability_reviewed, conflicts_resolved.
Jurisdictions is a distinct string list; adopted/applicability_reviewed/conflicts_resolved
are booleans; effective_from/effective_to/reviewed_on are dates; remaining fields are
nonempty strings. Null is valid partial evidence. Profile context must match the
request's entity, sector and activity; all affected jurisdictions and effective/review
periods need source support. See scripts/specialist_contract.py for the shared supplied
consistency method. It grants no legal or institutional acceptance.

Data contains exactly profile and the following groups. An empty collection is missing
coverage where its documentary/population method requires observations; it is not proof
that no risk exists. All comparative quantities preserve their original units and scope.

## relationship

| Claim field | Supported known value |
| --- | --- |
| relationship_id | nonempty string |
| respondent_id | nonempty string |
| respondent_legal_entity_id | nonempty string |
| respondent_jurisdiction | nonempty string |
| purpose | nonempty string |
| products | distinct string list |
| account_ids | distinct string list |
| jurisdictions | distinct string list |
| downstream_ids | distinct string list |
| downstream_allowed | boolean |
| payable_through | boolean |
| scope_reviewed | boolean |

## population

| Claim field | Supported known value |
| --- | --- |
| population_id | nonempty string |
| period_from | YYYY-MM-DD date |
| period_to | YYYY-MM-DD date |
| expected_event_ids | distinct string list |
| extract_complete | boolean |
| expected_count | nonnegative integer |
| received_count | nonnegative integer |
| reconciliation_ref | nonempty string |

## due_diligence

| Claim field | Supported known value |
| --- | --- |
| license_reviewed | boolean |
| ownership_reviewed | boolean |
| supervision_reviewed | boolean |
| respondent_controls_reviewed | boolean |
| nested_assessment_complete | boolean |
| payable_through_due_diligence_complete | boolean |
| edd_applicability_reviewed | boolean |
| edd_required | boolean |
| edd_completed | boolean |
| control_responsibility_ref | nonempty string |
| reviewed_on | YYYY-MM-DD date |

## activity

List with a distinct nonempty native `activity_record_id` label per retained workpaper. Every following field is a sourced claim.
| Claim field | Supported known value |
| --- | --- |
| economic_event_id | nonempty string |
| respondent_id | nonempty string |
| account_id | nonempty string |
| event_on | YYYY-MM-DD date |
| origin_jurisdiction | nonempty string |
| destination_jurisdiction | nonempty string |
| product | nonempty string |
| amount | nonnegative plain decimal STRING, max256 characters |
| currency | three uppercase currency letters |
| accounting_basis | enum: gross, net |
| downstream_id | nonempty string |
| end_customer_id | nonempty string |
| originator_details_present | boolean |
| beneficiary_details_present | boolean |
| payable_through | boolean |

## downstream

List with a distinct nonempty native `downstream_record_id` label per retained workpaper. Every following field is a sourced claim.
| Claim field | Supported known value |
| --- | --- |
| downstream_id | nonempty string |
| respondent_id | nonempty string |
| legal_entity_id | nonempty string |
| jurisdiction | nonempty string |
| nested | boolean |
| identities_available | boolean |
| dd_controls_observed | boolean |
| payment_control_owner | nonempty string |
| information_access_available | boolean |
| observed_on | YYYY-MM-DD date |
| evidence_ref | nonempty string |
| period_from | YYYY-MM-DD date |
| period_to | YYYY-MM-DD date |

## controls

List with a distinct nonempty native `control_id` label per retained workpaper. Every following field is a sourced claim.
| Claim field | Supported known value |
| --- | --- |
| respondent_id | nonempty string |
| account_id | nonempty string |
| period_from | YYYY-MM-DD date |
| period_to | YYYY-MM-DD date |
| owner | nonempty string |
| procedure | nonempty string |
| observation_ref | nonempty string |
| observation | enum: observed-pass, observed-fail, not-tested |
| observed_on | YYYY-MM-DD date |
| event_ids | distinct string list |

The companion [JSON shape schema](input-schema.json) helps exchange; native validation additionally enforces dated evidence, source access and semantic identity/scope.
