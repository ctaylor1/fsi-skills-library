# Input and source contract

The common `wealth-p0-v1` envelope requires nonempty `request_id`, `household_id`, ISO-date
`as_of`, `engagement` with capacity advisory/brokerage/private-bank/trust and jurisdiction US,
and `sources[]` with source_id, reference, owner, as_of and valid_until. Source observations
cannot postdate the request or expire before it. Registry metadata is user-supplied evidence,
not independently authenticated approval. Unknown item source IDs create needs-data.

Domain records (each material record includes `source_ids[]`):
- `client`: integer age 0–125 when known; human-recorded boolean impairment_flag when known.
- `history_coverage`: start/end ISO dates and citations establishing the supplied transaction
  and account-change history coverage. The cited evidence must support the relevant history;
  do not claim account-change completeness from transaction records alone. An assessed-absent
  change signal requires coverage through the entire configured change window, even when
  that window is longer than transaction lookback. Coverage is retained in signal evidence.
- `transactions[]`: unique txn_id, ISO date/timestamp, finite nonnegative amount, debit/credit,
  normalized counterparty, explicit lifecycle executed/proposed/pending/cancelled, source_ids.
  For executed rows, date is the execution timestamp; for proposed/pending rows, date is the
  request/observation timestamp, not a claimed future execution. `focal_txn_ids[]` must resolve
  uniquely to executed/proposed/pending activity. Cancelled rows may be supporting history.
  Missing lifecycle is rejected; adapters must never assume a proposed request executed.
- `lookback_days`: integer requested history length; window-only mode is unsupported.
- `config`: version, owner, engagement-matching capacity/jurisdiction, numeric parameters in
  domain-rules and source_ids. No synthetic fixture value is a production default.
- `trusted_contact`: on_file boolean; last_confirmed when present; collection_status
  declined/requested/not-requested when absent. Missing data is not a breach determination.
- `recent_changes[]`: type beneficiary/registration/address, date and source_ids. Empty list
  declares no changes in the supplied coverage; omitted list means unknown. An empty list
  with absent, uncited or insufficient coverage does not establish a negative observation.
- `observations`: observed_by (trained-human reference), source_ids; nullable booleans for
  third_party_present, new_caregiver_or_poa, confusion_observed, cannot_recall_transaction,
  repeated_questions, unusual_urgency, requests_secrecy, refuses_family_involvement,
  scam_narrative_flag. Unknown and false are different values.

The source hierarchy is transaction record, sourced CRM observation/context, and reviewed
policy configuration. Keep conflicting facts visible; do not substitute an agent inference.
Connectors, permission checks, actual completeness and policy approval are deployment work.
The output's digest covers the entire input snapshot; it is an identity check, not a signature
or authorization token. Keep snapshot access no broader than source access.

## Received issues

Top-level `upstream_issues` is an explicit array, empty only after reviewing received handoffs. Omission/null is accepted for older requests but yields needs-data, never an implicit empty inventory. Each row preserves `{artifact_id, code, message, status: unresolved|resolved, assignee, source_ids}`. Original identifiers and message are nonempty strings when known; unknown values stay null and produce findings. Assignee is a supplied person/role string or null; it is not inferred from configuration ownership. Optional `due_date` and `completion_date` are exact ISO dates or null. Other supplied issue metadata remains in the full retained row. Duplicate artifact/code pairs reject. An unmapped top-level `unresolved_issues` rejects until explicitly adapted without losing origins.

A resolved row additionally requires `resolution: {owner, reference, as_of, source_ids}`. Date cannot be future; every citation must resolve. This records human-supplied resolution evidence, not approval or independent verification. Unresolved/uncleared findings carry `origin_artifact_id`, `origin_code`, `origin_status`, assignee and source IDs. Entire rows remain in `result.upstream_issues`, `result.handoff_context.upstream_issues` and the snapshot. Context also preserves household, engagement and as-of identity. Reconstruction checks these values exactly. Comparing claimed source content and original identity against evidence remains an independent source-review responsibility.
