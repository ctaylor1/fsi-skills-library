# External acceptance capture contract, version 1.0

This is a local capture/replay contract. It does not implement authentication or authorize actions. The checker uses the existing [gateway contract](../../../shared/asset-management/gateway-contract.md), [engine contract](../../../shared/asset-management/specialist-engine-contract.md) and shared acceptance file/hash mechanics. The tool's fixed case inventory is authoritative; unsupported keys, case IDs, duplicate observation IDs and invalid references fail validation.

## Plan and version bindings

`prepare` emits `plan.json` and `observations-template.json`. The plan has schema `asset-management-external-plan/1.0`, assessment date, all 14 scope fields, services, selected package file/content hashes, checker/shared-contract/catalog hashes, exact case/prerequisite inventory and limitations. `plan_sha256` is the shared canonical JSON digest of the plan excluding itself: sorted keys, compact separators, UTF-8, finite numbers. Gateway request/content hashes retain the existing gateway's own canonical JSON convention. Engine hashes retain `native_integrity.canonical_hash`.

Services has exactly `gateway_policy` and `engine_pins`; each is an object or explicit `null`. Policy is the existing institution-administered gateway policy, including `token_env` as an environment-variable **name**, never a secret value. The offline replay supplies an internal synthetic token and does not read credentials. Engine pins has exactly `engine_id`, `engine_version`, `method_id`, `method_version`, `model_version`; all must be fixed known strings. Floating versions/profiles and placeholder scope strings are rejected. Null scope/services remain unknown and cannot yield a complete case record.

Any changed selected package, checker or listed contract/catalog requires a newly prepared plan. The plan digest is a consistency check, not a signature. Fix scope and versions before comparable operational evidence is collected; do not rehash a historical approval to make it appear current.

## Evidence packet

Top-level fields are exactly:

| Field | Contract |
| --- | --- |
| `schema_version` | `asset-management-external-records/1.0` |
| `plan_sha256` | Exact prepared plan digest |
| `provisions` | Array of `{id, owner, evidence}`; known unique ID from the plan's nine prerequisites, actual named accountable owner, evidence reference |
| `observations` | Array described below; empty is valid and means not run |

Every evidence reference is exactly `{ "path": "relative/file.json", "sha256": "64-lowercase-hex" }`. Paths are relative to the records JSON's directory, must resolve to nonempty regular files beneath that directory and cannot contain traversal or symbolic links. Hashes bind exact bytes. Retain an approved nonsecret evidence export rather than raw credentials or restricted data. Provision records and reviewer authorities are supplied assertions, not authenticated permissions.

Each observation has exactly:

| Field | Contract |
| --- | --- |
| `observation_id`, `case_id` | Unique nonempty observation identifier and one fixed plan case ID |
| `scope_sha256` | Shared canonical digest of the plan's full scope object |
| `observed_at` | UTC timestamp ending `Z`, no earlier than plan date and no later than assessment date |
| `evidence_kind` | `synthetic`, `institutional` or `unknown`; this is a supplied provenance label |
| `execution_kind` | `synthetic`, `captured-live` or `unknown`; a claimed captured-live event remains unauthenticated |
| `capture` | Reference to one JSON capture below |
| `reviewer` | Exactly `{id, role, authority}` with an authority evidence reference |
| `outcome` | Supplied `pass`, `fail` or `not-assessed`; mechanical failure overrides a supplied pass |
| `rationale` | Known explanatory text |
| `supporting` | Nonempty array of references to original audit/corroborating evidence exports |

Reviewers and provision owners must be supplied rather than guessed. A complete synthetic fixture may use conspicuously synthetic owners solely to test the checker. Such records cannot close actual cases.

## Gateway capture

Fields are exactly `schema_version` (`asset-management-gateway-capture/1.0`), `request`, `nonce`, `clock_values`, `exchanges`, `revocation`.

`request` is the existing exact seven-field gateway request: `request_id`, `dataset`, `object_id`, `as_of`, `knowledge_cutoff`, `purpose`, `audience`. Object and audience must equal the plan. `nonce` is the captured request nonce. `clock_values` is the actual ordered UTC check-clock array consumed by native freshness validation; none for a rejection before the first clock check, one for a stale/expired receipt or snapshot denial, two for content rejection and three for successful delivery. Transient exchanges consume no clock before a response. All clocks must precede or equal `observed_at`.

Each exchange is exactly `{operation, response, error}`. `operation` is `/v1/permissions` or `/v1/snapshots` in actual request order. `response` is the exact parsed response object and `error` is `null`, or `response` is `null` and `error` is `transient` or `denied`. Preserve permission and snapshot binding fields, license version, dates, records and content digest from the native gateway contract. Every exchange and clock must be consumed; additional or missing events fail the checker. The harness invokes the native connector with injected transport only, never HTTPS.

`revocation` must be `null` except for `gateway-revoked-read`. That case requires exactly `request_sha256`, `principal`, `effective_at`, `reason`, `evidence_id`, matching request/principal, with effective time between the permission checked time and snapshot precheck clock. Its captured snapshot request must fail with a denial. Include the actual identity/provider audit export among supporting evidence. Replay can test the resulting client behavior; it cannot prove that a real revocation caused the captured denial.

The retained native request and response bindings test exact principal, dataset, purpose, audience, dates and nonce. Synthetic transport does not exercise TLS, provider authentication, actual HTTP behavior or credential provisioning. Those remain explicit operational evidence obligations.

## Engine capture

Fields are exactly `schema_version` (`asset-management-engine-capture/1.0`), `review`, `request`, `result`, `benchmark`. The last four are the existing specialist native-contract objects. `review` requires full dated source records and object/currency/audience consistent with scope; `request` requires exact pinned engine/method/model, detached outcome-relevant inputs, context, purpose, source/acceptance references and expected metrics. Method/version must equal scope. `result` and `benchmark` bind the full request hash and their observation dates cannot exceed the observation record date.

The checker starts an isolated local worker to invoke `validate_specialist_common` and `review_engine`; it never calls an engine. Complete challenge requires a complete eligible result. Request/unit challenges require the specific native rejection. Unsupported status must withhold values. Benchmark breach must contain an actual out-of-tolerance comparison and withhold values; an unrelated unresolved issue cannot impersonate that case. Exact decimal strings or integers preserve financial precision. Actual model acceptance, supported product coverage, benchmark independence and source truth require human/provider evidence.

## Owner observation capture

Fields are exactly `schema_version` (`asset-management-owner-observation/1.0`), `case_id`, `scope_sha256`, `checks`, `unresolved_issues`. Checks is an object with exactly the following criterion IDs for the selected case:

| Case | Criterion IDs |
| --- | --- |
| `source-fidelity-and-license` | `field-mapping`, `completeness`, `economic-known-dates`, `permitted-use`, `license-expiry`, `source-conflicts` |
| `operational-recovery-and-rollback` | `monitoring-alerts`, `bounded-failure`, `authorized-recovery`, `rollback`, `failed-attempt-history`, `version-binding` |
| `professional-scope-review` | `reviewer-authority`, `scope-method`, `source-truth`, `limitations`, `output-usability`, `nine-gate-receipts` |

Each check has exactly `{outcome, observation, evidence}`: pass/fail/not-assessed, actual explanatory observation and an evidence reference. A failed check makes the case a recorded failure; an unassessed check or unresolved issue keeps it incomplete. `unresolved_issues` is an explicit array of explanatory strings, possibly empty. The checker checks completeness and bindings, not the professional merits or truth of the owner statements.

## Report interpretation

The report retains original observations, mechanical outcomes, issues, references, scope, plan/packet hashes and missing owner responsibilities. It never promotes evidence to acceptance. `not-run`, `incomplete-or-unresolved`, `recorded-failure`, `conflicting-observations`, `synthetic-replay-only` and `supplied-capture-unverified` are evidence states. More than one record for a case is conservatively conflicting; failures are not silently superseded. An institutional/captured-live label still produces only an unverified supplied capture.

All reports explicitly say source authentication was not performed, professional/external acceptance is not established, deployment is unauthorized and no financial action was taken. The output directory must be new; repeat assessments preserve old artifacts. No command return code is an institutional release decision.
