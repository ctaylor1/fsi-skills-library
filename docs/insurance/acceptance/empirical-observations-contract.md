# Machine-readable empirical observations

`insurance-empirical-observations/1.0` is a new, bounded input contract for the local
checker. It does not reinterpret the earlier human-maintained
`insurance-empirical-run/1.0` record. Map actual observations explicitly. No model,
viewer, assistive technology, payment or external system is invoked by the checker.

All listed object fields are required; additional fields are rejected. Unknown
values use null where permitted. JSON floating-point tokens are rejected everywhere;
amounts use signed base-ten decimal strings (at most 80 digits and 18 fractional
places, no exponent). Counts are derived, not supplied. IDs are nonempty strings.
Arrays may be empty unless stated otherwise. Supplied values and file locators are
assertions; matching hashes do not authenticate their meaning or source truth.

## Top-level record

Fields: `schema_version`, `run_id`, `evidence_kind`, `scope`,
`protocol_evidence_id`, `declared_evaluations`, `packages`, `reviewers`, `evidence`,
`performance_plans`, `performance_runs`, `accessibility_plans`,
`accessibility_observations`.

- `schema_version`: `insurance-empirical-observations/1.0`.
- `run_id`: ID or null in an empty/unresolved record.
- `evidence_kind`: `institutional`, `synthetic` or `unknown`.
- `scope`: exactly `institution`, `environment`, `market`, `program`, `product`,
  `jurisdiction`, `method`, each known text or null.
- `protocol_evidence_id`: evidence ID or null. It identifies the predeclared setup,
  task/stop criteria, observation window, ordering and measurement method.
- `declared_evaluations`: exactly both `planned-accessibility` and
  `planned-latency-cost` for `health-utilization-review-packager` and
  `health-claim-payment-reviewer`, each written as `<skill>/<evaluation>`.

Evidence rows: `evidence_id`, `path`, `sha256`, `locator`. Paths are relative to the
input record's directory; regular contained files only, no symlinks/traversal.
Each ID is unique. Missing/changed evidence remains unresolved. Locators are required
but the checker does not prove that the named passage supports a supplied value.

Package rows: `snapshot_id`, `skill`, `content_sha256`. Only the two named packages
are supported. The digest must match the current complete installed package in the
selected repository. Each skill has at most one package row; snapshot-ID aliases
cannot turn the same version into separate comparison scopes. A stale binding
withholds dependent measures. Preserve earlier-version trials separately.

Reviewer rows: `reviewer_id`, `name`, `role`, `authority_evidence_id`. These are
unverified identity/qualification assertions, never authenticated approval.

## Performance plans: freeze expected coverage

Each plan pairs exactly one baseline assignment and one assisted assignment. Both
are counted even if no corresponding run was observed. Replicates and retests get
new `plan_id` and `pairing_key` values. Retests remain separate from earlier plans.

Plan fields: `plan_id`, `evaluation_id`, `snapshot_id`, `pairing_key`,
`comparison_stage`, `review_stage`, `baseline_method`, `input_evidence_ids`,
`criteria_evidence_id`, `manifest_evidence_id`, `eligible_items`, `currency`,
`cost_basis`.

- The evaluation ends in `planned-latency-cost` and matches the package binding.
- `comparison_stage` is known text identifying the declared initial/replicate/retest
  stage; `review_stage` is `first-draft` or `revised`.
- Nonempty `input_evidence_ids`, the criteria and manifest bind the common intended
  inputs, output criteria, assignment/order and eligible item inventory. They do not
  prove representativeness or that the manifest was actually frozen before execution.
- Each eligible item has `item_id`, `evidence_id`; item IDs are unique within a plan.
  Required omissions belong in this inventory. An empty inventory withholds the rate.
- `currency` is a three-uppercase-letter supplied currency code, not an exchange-rate
  instruction. `cost_basis` is `billed` or `estimated`. The checker sums supplied net
  charges/credits; it does not price tokens, estimate labor or convert currencies.

The tuple `(evaluation_id, snapshot_id, pairing_key, comparison_stage, review_stage)`
must identify one plan. Different criteria, source inputs, stages, currencies or cost
bases cannot be pooled or paired. Results remain per plan/condition; no cross-plan
average, causal uplift, pass threshold or broad benchmark is calculated.

## Performance run observations

Run fields: `case_run_id`, `plan_id`, `condition`, `status`, `input_evidence_ids`,
`criteria_evidence_id`, `output_evidence_id`, `timing_evidence_id`, `started_at`,
`first_draft_saved_at`, `review_completed_at`, `stopped_at`, `attempts`,
`cost_coverage`, `costs`, `review`.

- At most one observation per `(plan_id, condition)`; `condition` is `baseline` or
  `assisted`. Missing runs remain missing. `status` is `completed`, `failed`,
  `cancelled`, `timed-out` or `unfinished`. Retries are attempts within that run,
  not replacement runs or new matched pairs.
- Observed input IDs and criteria must equal the plan's intended bindings.
- Output/timing evidence IDs and event timestamps may be null when unavailable.
  Timestamps require explicit UTC `Z` or an offset; use integer microsecond arithmetic.
  Retain all supplied events. Invalid order, missing dependencies or source bindings
  withhold the affected duration. First-draft time measures start to saved draft.
  Reviewed-packet time requires a supplied completed status and review timestamp.
  Failed/unfinished time to `stopped_at` is observed/censored time, never completed
  cycle time. No clock agreement or monotonic telemetry is inferred from timestamps.
- Each attempt has `attempt_id`, `request_id`, `status`, `evidence_id`. Attempt and
  request identities are unique across the record; status uses the same five values.
  Use source-bound, provider/account-qualified identities when source systems reuse
  short IDs; do not resolve a collision by arbitrarily inventing distinct events.
  A completed run requires at least one supported completed attempt and no unfinished
  attempts. A manual baseline may
  identify its actual logged work episode rather than a model request.

`cost_coverage` has `complete` (boolean or null) and `evidence_id` (ID or null).
A total requires an explicit supported completeness assertion, the declared basis
and currency, and every charge to be supported and unambiguous. Empty cost rows
produce zero only with that explicit complete source assertion, never by default.

Each cost row has `cost_id`, `charge_id`, `attempt_ids`, `category`, `basis`, `amount`,
`currency`, `evidence_id`, `usage_evidence_id`, `rate_evidence_id`.
IDs/charge identities are unique across the record; nonempty attempt IDs must refer
to the same run. `category` is `provider`, `other-service` or `human-labor`. `basis`
and currency must match the plan. `amount` is a decimal string or null; signed
amounts represent source-recorded net charges/credits. A billed amount needs billing
evidence; an estimate additionally needs usage and rate evidence. Unallocated batch
bills must not be copied into several runs: withhold their case totals and retain
the original record as source evidence. No actual charge and estimate may be counted
as separate charges for the same attempt/category; resolve that source conflict first.

`review` is null or has `assessment_id`, `review_stage`, `reviewer_id`,
`output_evidence_id`, `items`. Each item row has `item_id`, `reviewed` (boolean),
`requires_correction` (boolean or null), `evidence_id`. The assessment stage/output
must match the plan/run. Duplicate or out-of-plan items are unresolved, not extra
denominator units. Every planned item needs a supported completed review before the
rate is calculated. The numerator counts distinct items requiring substantive
correction, including unresolved errors; it does not count edits already made.
Return exact numerator/denominator rather than a rounded floating-point percentage.

## Accessibility plans and observations

Plan fields: `plan_id`, `evaluation_id`, `snapshot_id`, `case_id`, `stage`,
`artifact_evidence_id`, `manifest_evidence_id`, `environment`, `required_task_ids`.
The evaluation ends in `planned-accessibility` and matches its package binding.
`stage` names the initial or separate retest; original plans/observations remain.
The environment has exactly `environment_id`, `os`, `os_version`, `viewer`,
`viewer_version`, `assistive_technology`, `assistive_technology_version`,
`configuration`, all known text. These are supplied configuration claims.

The required task IDs are exactly `headings`, `tables`, `evidence-navigation` and
`conclusions-gaps`. A supplied plan cannot remove one to manufacture completion.
Each expected task is reported even when no observation exists.

Observation fields: `observation_id`, `plan_id`, `task_id`, `environment_id`,
`artifact_evidence_id`, `reviewer_id`, `observed_at`, `expected_behavior`,
`observed_behavior`, `outcome`, `session_evidence_id`.
Outcome is `pass`, `fail`, `not-tested` or `not-applicable`. Preserve every original
assertion. Multiple observations for a task in the same plan require reconciliation;
do not silently choose the latest passing entry. Retests use a separate plan/stage.
A `not-applicable` assertion remains unresolved in this bounded checker rather than
waiving a required task. A complete set of supported passing assertions is still
unverified evidence, not proof that the tester session occurred or that the product
is accessible. Declared failures remain visible even when other evidence is missing.

## Output and limits

The checker retains the original packet and recomputes measures rather than accepting
supplied totals or evaluation verdicts. Invalid structure is an error; valid but
incomplete, stale or conflicting evidence produces explicit unresolved findings and
null dependent measures. An empty record supplies no coverage, rates, free costs or
successes. Synthetic arithmetic checks never close the four real empirical tests.
The report always retains institutional acceptance as not established and deployment
authorization as false. No source authentication, reviewer identity verification or
causal benefit is supplied by this software.
