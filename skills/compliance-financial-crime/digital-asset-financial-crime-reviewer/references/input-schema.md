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

The supported native `workflow.context.activity` is exactly `digital-asset-review`;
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
| scope | case_id, affected_jurisdictions, snapshot_id, snapshot_on, source_dataset_id, expected_event_ids, extract_complete, required_stablecoin_obligation_ids, stablecoin_actor_ids |
| transfers | record_id, event_id, economic_event_id, network, chain_id, token_contract, transaction_hash, event_index, token_decimals, atomic_units, from_wallet, to_wallet, finality_status, block_reference, observed_on, exposure_tags, economic_role, asset_kind, source_dataset_id, snapshot_id |
| attributions | attribution_id, network, chain_id, wallet, actor_id, actor_kind, method_ref, method_version, confidence, observed_on, limitations, jurisdictions |
| stablecoin_obligations | obligation_id, actor_id, actor_role, network, chain_id, token_contract, method_ref, method_version, obligation_kind, applies, observed_control, observed_on, artifact_ref, jurisdictions |

See domain rules for which independent observations survive each missingness or scope condition. Complete/partial synthetic fixtures in `evals/files` are reproducible examples, not institutional evidence.

## Known-value vocabularies

Null remains an explicit unknown; it is not another affirmative enum value.

| Section / field | Allowed known values |
| --- | --- |
| transfers.finality_status | `final`, `pending`, `reorged` |
| transfers.economic_role | `transfer`, `bridge-source`, `bridge-destination`, `mint`, `burn`, `fee` |
| transfers.asset_kind | `token`, `stablecoin` |
| attributions.actor_kind | `person`, `entity`, `vasp`, `unhosted-controller` |
| attributions.confidence | `tentative`, `corroborated` |
| stablecoin_obligations.actor_role | `issuer`, `redeemer`, `intermediary`, `reserve-custodian` |
| stablecoin_obligations.obligation_kind | `redemption-control`, `reserve-evidence`, `transfer-information` |
| stablecoin_obligations.observed_control | `met`, `failed`, `unknown` |
