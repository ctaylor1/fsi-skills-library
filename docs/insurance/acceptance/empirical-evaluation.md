# Insurance empirical evaluation protocol

Use this protocol for the four still-open evaluations below. The
[empty run record](empirical-run-template.json) is a human-maintained record, not a
validated input schema or an executed test. Creating or completing a checklist
does not establish an empirical result.

The optional [local evidence checker](empirical-checker.md) uses a separate
[machine observation contract](empirical-observations-contract.md) with explicit
expected inventories. Map actual records into that format; the human-maintained
form below is not directly executable and no checklist creates a passing result.

| Package | Declared evaluation |
| --- | --- |
| `health-utilization-review-packager` | `planned-accessibility` |
| `health-utilization-review-packager` | `planned-latency-cost` |
| `health-claim-payment-reviewer` | `planned-accessibility` |
| `health-claim-payment-reviewer` | `planned-latency-cost` |

## Freeze the intended test before execution

Create a new run record; preserve earlier runs and failures. Record the actual
institution, environment, audience, market, program, product, jurisdiction, method,
package digest, case population and observation window. Use authorized, necessary
records and actual scope/access/retention evidence. Deidentification does not itself
establish permission. Do not place member details in filenames or public evidence.

The accountable evaluation owner and qualified reviewers must agree and retain:

- The case manifest, inclusion/exclusion reasons, task instructions and complete
  input inventory. Include ordinary, missing/conflicting and difficult cases;
  record why the set represents the intended workload rather than assuming it does.
- The required output and completion criteria, accessibility tasks, reviewer
  correction units, timing boundaries, timeout/stop rules and cost basis.
- A named baseline method, its actual tool versions and the same case inputs and
  output criteria for the assisted condition. Record assignment and ordering before
  execution. Counterbalance order or use independent reviewers where feasible;
  record prior exposure, learning/carryover, context reuse, warm-up and configuration
  changes. A convenient before/after comparison does not establish causal benefit.
- Reviewer identities, roles and asserted qualification/authority evidence. These
  are supplied assertions, not authenticated professional approval.

An absent setup field remains null and blocks its dependent conclusion. Empty
measurement arrays mean no observations supplied, not zero work, zero cost or success.
Use the record's `evidence` array for each actual retained file: `evidence_id`,
relative `path`, `sha256`, precise `locator`, version/date and access classification.
Use those IDs in every observation. Hashes bind bytes; they do not authenticate them.

Populate `package_snapshots` with unique `package_snapshot_id` values, package names,
complete content digests and source manifest evidence IDs. The fully qualified
`evaluation_id` must identify that snapshot's package and its declared evaluation;
the same short case ID in two skills is not the same case. Give each `reviewers`
entry a stable reviewer ID, actual name,
role and qualification/authority evidence IDs. Give `environments` and
`runtime_configurations` stable IDs and retain the actual names, reported versions,
settings, tools and configuration evidence; unknown model/version identity stays null.
No row in this human record substitutes for a source document or native validator.

## Observe accessibility in the actual delivery environment

A qualified accessibility tester using the intended assistive technology must test
an actual rendered packet. Record operating system, application/viewer, assistive
technology and their versions, configuration, artifact/export digest, task order
and tester. A Markdown source review or automated checker may support this work;
neither substitutes for the actual session. A different export/viewer is a different
configuration and needs its own observed result.

| Required task | Observation to retain |
| --- | --- |
| Navigate headings | Use the tester's heading-navigation commands to locate scope, evidence, unresolved issues and decision status; retain actual announced labels, order and any navigation failure. |
| Read tables | Move through criterion/observation or payment rows and columns; record whether header associations, units, source identity, contrary evidence and unknown values remain understandable in context. |
| Follow evidence | Find and activate descriptive evidence links using the intended input method, reach the precise authorized source location, and return to the packet without losing context. Record inaccessible, wrong or ambiguous targets. |
| Read conclusions and gaps | Demonstrate that missing values, conflicts, owner questions and withheld decisions are perceivable without relying on color alone; test agreed zoom/reflow or other required settings in the actual viewer. |

Create one `accessibility_observations` entry per task/session with `observation_id`,
`evaluation_id`, `package_snapshot_id`, `case_id`, `condition`, `session_id`, `task_id`, `artifact_evidence_id`,
`environment_id`, `tester_id`, actual `steps`, `expected_behavior`, `observed_behavior`,
`outcome`, `evidence_ids`, `issue_ids` and `supersedes_observation_id` (null initially).
Outcomes are `pass`, `fail`, `not-tested` or `not-applicable`. A not-applicable claim
needs the predeclared reason and reviewer evidence; do not omit a required table or
link task merely because the artifact is inconvenient to test.

Retain the first failure, attempted correction, changed artifact digest and a new
retest observation. Report unresolved tasks/configurations explicitly. An overall
observed pass requires all applicable required tasks to have actual passing evidence;
it describes only those cases and configurations. It is not a broad accessibility
certification or institutional acceptance.

## Measure preparation, cost and correction on matched cases

Retain one `case_runs` entry for **every assigned case and condition**, including
failed, cancelled, timed-out and unfinished work. Give each attempt a unique ID and
link retries to the parent case run. Never replace a failed first attempt with a retry.

For each case run record `case_run_id`, `evaluation_id`, `package_snapshot_id`,
`case_id`, `pairing_key`, `comparison_stage`, `condition`, `assignment_order`,
`input_manifest_evidence_id`, `output_evidence_id`, `runtime_configuration_id`,
`started_at`, `first_draft_saved_at`, `review_completed_at`, `stopped_at`,
`elapsed_observed_seconds`, `timing_evidence_ids`, `status`, `attempt_ids`,
`reviewer_id`, `correction_manifest_evidence_id`, `review_complete` and `issue_ids`.
Unknown values remain null. Status is `completed`, `failed`, `cancelled`, `timed-out`
or `unfinished`; completion requires the predeclared usable-output review criteria.

`case_run_id` is unique throughout the run record. Predeclare a `pairing_key` for
the same case inputs and task criteria across baseline and assisted conditions;
both conditions retain the evaluation and package-snapshot identity being compared,
even when the baseline does not load that skill. A pair is identified by
`(run_id, evaluation_id, package_snapshot_id, pairing_key, comparison_stage)` and
has at most one baseline and one assisted case run. `comparison_stage` distinguishes
the initial trial from a separately identified retest. Explicit planned replicates
need distinct pairing keys linked to their shared case; retries stay in the original
case run and never create extra cases or pairs. Missing or inconsistent inputs,
criteria, stage or package identity prevent a valid matched pair.

Use explicit timezone timestamps normalized to UTC and retained monotonic elapsed
telemetry where available. State the clock and instrumentation limits. Start the
end-to-end clock when the authorized input packet is released to the assigned
workflow; stop at the saved first draft, and separately at completion of the agreed
review/corrections. Include retries, queue waits and intervention in end-to-end time;
record active human time and model/service time separately if actually instrumented.
Do not subtract pauses after observing the result or call service time total workflow
time. Invalid event order or unavailable timing withholds the dependent duration.

Unfinished and timed-out elapsed time is observed time to the cutoff, not completed
cycle time. Show the full assigned denominator, each terminal state, missing
telemetry and unmatched pairs. Completed-only durations must be labeled and reported
alongside the unfinished/failure counts; do not treat excluded cases as fast successes.

### Cost and retry reconciliation

Each `attempts` row records `attempt_id`, `case_run_id`, `evaluation_id`,
`package_snapshot_id`, `parent_attempt_id`, actual
provider request/job identity, model/configuration, status, usage units and
`usage_evidence_ids`. Each `cost_entries` row records a unique `cost_entry_id`,
`attempt_ids`, billing transaction identity, `basis`, exact decimal `amount`,
`currency`, `usage_evidence_ids`, `rate_evidence_ids`, `billing_evidence_ids` and
`included_in_total`. Unknown amounts, usage or prices remain null, never zero.
Attempt IDs are unique throughout the run; their evaluation and snapshot IDs must
match the referenced case run. A parent attempt belongs to that same case run.
Cost entries retain that identity through their explicit attempt IDs; do not join
costs by an unqualified case label.

Choose and label one cost basis: actual billed charge, or an estimate from retained
usage and the applicable versioned rate record. Distinguish model/provider charges,
other service charges and human labor. Retain actual billing totals separately from
estimates; reconcile them rather than adding both for the same usage. Token input,
output and caching classes need the provider's actual units and charging rules.
Do not assume a free retry, infer prices or use a current rate for a different period.

Deduplicate request and billing identities so retries appear once each and batched
charges are not repeated per case. If a bill cannot be allocated reliably, retain it
at batch level and leave case cost unknown. Include failed and unfinished attempts
in the batch ledger. Incomplete charge coverage withholds a complete batch total;
an identified partial subtotal must retain its missing coverage. Never mix currencies
or assume an exchange rate. Report completed-case cost separately from total batch
cost; neither silently includes the other's allocation basis.

### Reviewer correction rate

Before outputs are reviewed, define an eligible atomic item and freeze an item
manifest per case from its task requirements and authorized source evidence. Examples
are a required fact, amount/unit, source binding or missingness statement. Apply the
same manifest and substantive-correction rules to both conditions. Required omissions
stay in the denominator; a short output must not gain an advantage by omitting items.

Assess the first saved draft before correction. Preserve its ratings; any revised
artifact has a separate assessment and must not replace the first-pass result.
Each `correction_items` row records `assessment_id`, `review_stage`, `case_run_id`,
`evaluation_id`, `package_snapshot_id`,
`item_id`, `output_evidence_id`, source/requirement `evidence_ids`, `reviewed`,
`requires_substantive_correction`, correction category, reason, before/after artifact
locators and actual reviewer. Predeclare whether style changes qualify; report edit
count or human minutes separately. Count each eligible item once per assessment even
if it needs several edits; do not pool first-draft and retry assessments as new cases.
The evaluation and snapshot IDs must match the referenced case run. An assessment
belongs to one case run, one output artifact and one review stage; `(assessment_id,
item_id)` is unique. `review_stage` distinguishes first-draft review from a separately
identified revised-output review, without changing the case run's comparison stage.

Correction rate = distinct eligible items requiring substantive correction divided
by distinct eligible items reviewed, **only after all eligible items in the frozen
manifest have been reviewed in that assessment**. Otherwise report coverage and observed corrections
and leave the case rate null. A zero eligible denominator also yields null. For a
pooled rate, sum these distinct item counts over a declared complete comparable
cohort; do not average case percentages without their denominators. Keep failed
case review coverage visible rather than silently excluding it from a quality claim.
The numerator is items **requiring** substantive correction, including unresolved
items, not the count that someone has already edited.

The template's `measurements` is an empty array. Append a separate measurement row
only when an actual scoped assessment exists; retain unknown quantities as null.
Do not replace an earlier summary to store another condition or review stage.

| Measurement row fields | Meaning |
| --- | --- |
| `measurement_id`, `evaluation_id`, `package_snapshot_id` | Unique measurement identity and the exact evaluation/package version. |
| `condition`, `comparison_stage`, `review_stage`, `cohort_manifest_evidence_id`, `measurement_scope_evidence_id` | One declared cohort, condition and stage, with cutoff, units, inclusion rules and predeclared aggregation. |
| `case_run_ids`, `assessment_ids`, `evidence_ids` | Exact underlying runs, correction assessments and supporting observations; all must match the row's scope. |
| `assigned_case_condition_count`, `completed_case_condition_count`, `failed_case_condition_count`, `timed_out_case_condition_count`, `cancelled_case_condition_count`, `unfinished_case_condition_count`, `missing_telemetry_count` | Actual coverage and outcomes for that scope; preserve missing observations. |
| `complete_matched_pair_count`, `unmatched_case_count`, `comparison_summary_evidence_id` | Explicit pairing coverage and the retained pairwise comparison. |
| `first_draft_wall_seconds`, `reviewed_packet_wall_seconds`, `aggregation_method`, `duration_completed_count` | Observed duration summary, its method and denominator; never mix censored time with completed duration. |
| `batch_provider_cost`, `batch_other_service_cost`, `batch_human_labor_cost`, `currency`, `cost_basis`, `cost_coverage_complete` | Sourced charges or separately labeled estimates for the exact scope; unsupported totals remain null. |
| `eligible_correction_item_count`, `reviewed_correction_item_count`, `items_requiring_substantive_correction_count`, `correction_rate` | Distinct item counts and the fully reviewed rate for one condition and review stage. |

Keep baseline, assisted, first-draft and revised-output summaries in separate rows;
do not pool their correction counts or rates. A new package digest or retest stage
also gets new identities. Retain the full all-condition ledger and matched-pair
comparison in the cited comparison artifact, rather than treating a pooled summary
as either condition's result.

Report matched case-level baseline/assisted time, cost and correction counts with
actual denominators, failures and missing pairs. Predeclare aggregation and outlier
handling; retain every excluded observation and reason. Small selected trials are
descriptive. No measured uplift, causal benefit or general performance claim follows
from a prepared protocol or unexecuted baseline.

## Record findings and hand off to the existing owners

Add `evaluation_results` only after actual review: `evaluation_id`, `package_snapshot_id`, case/configuration
coverage, `status`, supporting `evidence_ids`, `reviewer_id`, unresolved issue IDs and
limits. Use `not-run`, `partial`, `observed-pass` or `observed-fail`; an incomplete
test is not a pass. Keep first-pass and retest results distinct. A performance result
must report observed measurements even when it fails an agreed target; a target is
not an observation. Retain an issue register with evidence, owner role, disposition
and separately linked retest evidence.

The [Operations Performance Analyzer](../../../skills/finance-operations/operations-performance-analyzer/SKILL.md)
owns complete work-episode/window analysis. Its
[native schema](../../../skills/finance-operations/operations-performance-analyzer/references/schema.md)
requires its own scope, source profile, complete inventory, queue controls and episode
mapping. This empirical record is **not** receiver-native input: any use requires
explicit source-bound mapping and the receiver's validators. Its completed-cohort
means exclude non-completions and do not compute the correction rate or establish
causal improvement; retain the full trial failure/censoring ledger alongside them.

The [acceptance workflow](README.md) still governs actual institution-scoped review.
This protocol supplies no clinical, legal, payment, network, source-access, deployment
or external-action authority. All four empirical cases remain unassessed until their
actual required observations and review evidence exist.
