# Native input contract

The [JSON Schema](input-schema.json) documents structural shape. Native validation is
authoritative for exact typed facts, date/access rules, enum/method choices and
cross-record identities; passing the shape schema alone is insufficient.

Top-level keys are exactly `request_id`, `object_id`, `object_type`, `as_of`,
`knowledge_cutoff`, `workflow`, `sources`, `data`. Dates are real YYYY-MM-DD with
knowledge_cutoff<=as_of. Workflow declares actual institution/legal entity, subject,
capacity, represented party, jurisdiction, business line, purpose, sector and activity;
role, classification, exact audience/allowed audiences, source versions and unresolved
issues are explicit. Sources retain dates, version, permitted audiences, classification
and globally unique `fact_id/value/excerpt` records.

The supported native `workflow.context.activity` is exactly `legal-arrangement-control`;
matching an unrelated profile/context label does not select this method.

Every domain field except a collection's native record ID is exactly
`{value,source_refs,fact_ids}`; each referenced source contributes an exact typed fact.
Unknown values are explicit null and remain valid partial evidence. Extra fields,
malformed types, duplicate native IDs, duplicate JSON keys and non-finite values stop.
Missing/inconsistent source facts withhold dependent conclusions. Empty data lists do
not establish a complete population without the separate source-bound scope evidence.

`data.profile` follows the bundled [specialist helper](../scripts/specialist_contract.py):
16 exact claims declare profile/method ID/version, sector/activity/entity/jurisdictions,
effective/review dates, reviewer/authority scope and adoption/applicability/conflict
review assertions. No default profile or jurisdiction is selected.

| Data section | Required fields |
| --- | --- |
| profile | profile_id, version, sector, activity, jurisdictions, legal_entity_id, effective_from, effective_to, reviewed_on, review_owner, authority_scope, method_ref, method_version, adopted, applicability_reviewed, conflicts_resolved |
| scope | legal_characterization, characterization_method_ref, characterization_method_version, arrangement_id, arrangement_type, governing_jurisdictions, administered_jurisdictions, required_role_types, roles_population_complete, powers_population_complete, conflict_search_complete, document_precedence_reviewed, authoritative_document_refs, qualifying_power_types, period_from, period_to |
| roles | role_record_id, role_id, holder_id, holder_kind, role_type, arrangement_id, document_ref, document_version, valid_from, valid_to, member_person_ids, identity_reviewed, scope_reviewed, jurisdictions |
| powers | power_record_id, power_id, role_id, arrangement_id, power_type, direct, exercisable, subject_role_ids, through_role_ids, document_ref, document_version, valid_from, valid_to, human_control_assessment, reviewer_id |
| instruments | instrument_record_id, document_ref, version, arrangement_id, effective_from, effective_to, revokes_document_refs, execution_reviewed, completeness_reviewed |
| conflicts | Explicit list; empty only when its absence is separately meaningful under the domain method |

See domain rules for which independent observations survive each missingness or scope condition. Complete/partial synthetic fixtures in `evals/files` are reproducible examples, not institutional evidence.

## Known-value vocabularies

Null remains an explicit unknown; it is not another affirmative enum value.

| Section / field | Allowed known values |
| --- | --- |
| scope.arrangement_type | `express-trust`, `similar-arrangement`, `foundation`, `partnership` |
| scope.legal_characterization | `arrangement-under-supplied-method`, `legal-person-under-supplied-method`, `not-established` |
| roles.holder_kind | `person`, `entity`, `beneficiary-class` |
| roles.role_type | `settlor`, `trustee`, `protector`, `beneficiary`, `beneficiary-class`, `foundation-council`, `partner`, `general-partner`, `other-controller` |
| powers.power_type | `appoint-remove`, `distribution-veto`, `investment-direction`, `amend-revoke`, `reserved`, `other-control` |
| powers.human_control_assessment | `control-candidate`, `not-control`, `not-established` |
