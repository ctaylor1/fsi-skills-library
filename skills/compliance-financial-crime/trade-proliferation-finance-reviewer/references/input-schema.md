# Native input contract

Top level is exactly request_id, object_id, object_type, as_of, knowledge_cutoff,
workflow, data and sources. object_type is `trade_proliferation_finance_review`. Native subject
identity must match its domain scope. Use the unchanged compliance-foundation/2.0
workflow/source format; add explicit context.sector and context.activity. Sources retain
unique versions, dates, classification, permitted audiences and globally unique
fact_id/value/excerpt records. The requested domain activity is `trade-finance`;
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

## trade

| Claim field | Supported known value |
| --- | --- |
| trade_id | nonempty string |
| shipment_id | nonempty string |
| invoice_id | nonempty string |
| economic_event_id | nonempty string |
| goods_code | nonempty string |
| quantity_unit | nonempty string |
| currency | three uppercase currency letters |
| buyer_id | nonempty string |
| seller_id | nonempty string |
| end_user_id | nonempty string |
| jurisdictions | distinct string list |
| route | distinct string list |
| intended_use | nonempty string |
| period_from | YYYY-MM-DD date |
| period_to | YYYY-MM-DD date |

## review

| Claim field | Supported known value |
| --- | --- |
| documents_complete | boolean |
| payments_complete | boolean |
| expected_payment_event_ids | distinct string list |
| expected_document_ids | distinct string list |
| required_document_kinds | distinct string list |
| restriction_review_complete | boolean |
| legal_interpretation_ref | nonempty string |
| end_use_reviewed | boolean |
| ownership_reviewed | boolean |
| reviewed_on | YYYY-MM-DD date |

## documents

List with a distinct nonempty native `document_id` label per retained workpaper. Every following field is a sourced claim.
| Claim field | Supported known value |
| --- | --- |
| kind | enum: invoice, transport, packing, customs, end-use |
| trade_id | nonempty string |
| shipment_id | nonempty string |
| invoice_id | nonempty string |
| economic_event_id | nonempty string |
| record_version | nonempty string |
| goods_code | nonempty string |
| quantity | nonnegative plain decimal STRING, max256 characters |
| quantity_unit | nonempty string |
| amount | nonnegative plain decimal STRING, max256 characters |
| currency | three uppercase currency letters |
| buyer_id | nonempty string |
| seller_id | nonempty string |
| end_user_id | nonempty string |
| intended_use | nonempty string |
| issued_on | YYYY-MM-DD date |
| authoritative | boolean |

## payments

List with a distinct nonempty native `payment_record_id` label per retained workpaper. Every following field is a sourced claim.
| Claim field | Supported known value |
| --- | --- |
| economic_event_id | nonempty string |
| trade_id | nonempty string |
| shipment_id | nonempty string |
| invoice_id | nonempty string |
| amount | nonnegative plain decimal STRING, max256 characters |
| currency | three uppercase currency letters |
| payer_id | nonempty string |
| payee_id | nonempty string |
| paid_on | YYYY-MM-DD date |
| accounting_basis | enum: gross, net |

## restrictions

List with a distinct nonempty native `restriction_id` label per retained workpaper. Every following field is a sourced claim.
| Claim field | Supported known value |
| --- | --- |
| subject_id | nonempty string |
| goods_code | nonempty string |
| jurisdiction | nonempty string |
| regime_ref | nonempty string |
| regime_version | nonempty string |
| effective_from | YYYY-MM-DD date |
| effective_to | YYYY-MM-DD date |
| listed_or_controlled | boolean |
| authorization_ref | nonempty string |
| authorization_accepted | boolean |
| assessed_on | YYYY-MM-DD date |
| reviewer_id | nonempty string |

The companion [JSON shape schema](input-schema.json) helps exchange; native validation additionally enforces dated evidence, source access and semantic identity/scope.
