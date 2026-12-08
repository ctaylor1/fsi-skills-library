# AM empirical acceptance protocol

This protocol defines the local evidence handoff for a future, scoped pilot. It
does not report a completed study. Institution resources, representative users,
approved runtimes, source entitlements, viewer environments and qualified
reviewers have not been supplied. The current packet has no performance runs,
charges, correction reviews or accessibility sessions. Missing observations stay
absent; unknown identifiers, tokens and other values stay `null`.

The checker can validate bindings and arithmetic. It cannot authenticate a person,
session, invoice, permission or institutional decision. It never runs a provider,
executes a transaction, changes a production system or grants deployment authority.
Even a complete record is reported as **supplied and unverified**. Synthetic unit
fixtures establish software behavior only.

## Select the pilot before collecting observations

Choose representative workflows and a named study owner, then bind the relevant
package digests. A workflow can cover several packages when its mapping explains
which output and controls exercise each package. One plan per package is neither
required nor sufficient. Different native outputs need appropriate tasks; a text
research packet, spreadsheet and interactive review flow need not share the same
accessibility tasks. The 128 potential package/measurement slots in the default
64-package inventory are **scoping placeholders**, not 128 required tests or an
acceptance denominator. A selected subset produces only that subset's slots.

Freeze the full case/stage inventory, baseline/assisted assignments, identical
input snapshot, output criteria, eligible correction items and planned runtimes
before collecting observations. Assign each replicate a distinct case identifier.
An approved study protocol must define case selection, sample size, randomization
or counterbalancing, reviewer independence, stopping rules, retries, excluded
items and analysis limits. The checker does not infer representative coverage or
validate the study design. Keep protocol and plan-manifest evidence; seal each
plan with `plan_hash` before execution. A seal binds content, not proof that it
was actually frozen before work began.

Declare all 14 scope fields, study ID, timezone-aware assessment cutoff, baseline
method, runtime identities/versions and any model identity/version. Use `null`
where genuinely unknown. Unknown scope or required runtime identity prevents a
qualified pair; a checker does not infer the model from surrounding prose.

## Timing, failures and comparisons

Each performance plan expects exactly one assignment per condition: `baseline`
and `assisted`. Retries are attempts inside that assignment. Preserve all attempts
and their distinct request IDs, including failures, cancellation and timeouts.
Record start, first draft, reviewed packet and stopping timestamps from a bound
timing source. Define the same clock boundaries and review stage for both
conditions, including retrieval, tool work, waiting and reviewer work where the
protocol requires them. Do not substitute an executor's aggregate runtime for
end-to-end workflow latency.

The checker uses integer microseconds, explicit timezones and exact rational
arithmetic. It enforces plan freeze ≤ start ≤ first draft ≤ reviewed packet ≤ stop
≤ assessment cutoff for completed assignments. A failed, cancelled, timed-out or
unfinished assignment retains elapsed time as **censored**, never completed cycle
time. Missing or conflicting expected assignments are visible. No best retry is
selected and no missing assignment is silently dropped.

Only a fully bound, completed baseline/assisted pair produces differences:
`assisted − baseline` for first draft seconds, reviewed packet seconds, comparable
cost and correction rate. A positive difference means more time, cost or
corrections. Fractional correction differences remain exact numerator/denominator
objects. These are descriptive differences, not a causal benefit, population
estimate, confidence interval or production service-level claim. No aggregate
speedup is calculated from unequal cohorts or censored assignments.

## Correction burden

Freeze the eligible item IDs and review stage. Use a stable unit appropriate to
the output, such as decision-relevant claims, reconciliation rows or controls.
Do not replace a missing review with zero corrections. The numerator is the count
of reviewed eligible items requiring correction at the declared stage, including
unresolved corrections. The denominator is the full frozen eligible population.
A partial review retains supported reviewed and correction counts but has no
rate and no completed reviewed-packet time. Reviewer identity, role and authority
evidence must be supplied; their authenticity and qualifications remain external
review obligations. Item evidence supports supplied reviewer assertions; the
checker does not determine whether a claim is correct or a correction justified.

## Costs and token provenance

Use one currency and one cost basis per paired plan. Billed and estimated charges
must not be mixed. Bind every charge to its included attempt IDs, including
failed attempts, and retain signed credits. A complete coverage declaration is
required; a partial invoice is not total workflow cost. State the included
categories in the protocol and do not imply provider charges include labor or
other services. A missing amount or unknown coverage produces `null`, not zero.
An explicit, sourced zero charge is allowed. No exchange rate or rate card is
invented. Usage and rates must be independently supplied and versioned through
their hashed evidence files. Estimated charges must equal exact quantity × rate;
split complex pricing into separate, inspectable charge lines or leave it
unresolved. Preserve uncertainty in billing attribution.

Input/output token counts remain `null` unless supplied by matching evidence.
Knowing the model does not reveal its tokens or prices. Conversely, a billed
amount can be known without token counts. The checker does not estimate token
usage, fetch prices or authenticate a provider invoice.

## Accessibility observations

Freeze the intended audience, exact output artifact, viewer/OS versions,
assistive-technology versions and expected task behavior. Choose tasks appropriate
to that deliverable: for example heading navigation and source traversal in a
research packet, table/header association in a workbook, or keyboard access and
error recovery in a review interface. Document why the chosen workflows cover
the selected packages and audiences. A qualified tester must use the actual
artifact and environment, retain session evidence and record each expected task's
observed behavior and result. Static text, parser, structure or style checks are
not actual accessibility observations.

Missing tasks, changed artifacts/environments, unsupported sessions and conflicting
observations remain unresolved. A recorded failure remains visible even if a
later pass is added; a new retest requires a separately identified, frozen plan
and an explicit link in its mapping evidence. `supplied-pass-unverified` describes
an assertion with consistent file bindings, not accessibility certification.

## Record and source contracts

`empirical-record.schema.json` is the exported closed record schema. Every field
is required; nullable fields explicitly permit unknown values. Evidence paths are
relative to the record's directory and must be contained regular files; symbolic
links, traversal and hardlinked evidence aliases are rejected. IDs, digests and
expected inventories must be unique. JSON duplicate keys, nonfinite values,
floating-point costs and boolean token counts are rejected.

Evidence IDs may be reused wherever the same source applies; do not create new
IDs aliasing the same file. General evidence files include a locator for the
supporting passage. The following machine-readable source files additionally
bind values to their exact supplied record. These are evidence transcriptions;
keep the original logs/invoices/session material and their source lineage for
human review. Matching a transcription does not authenticate its contents.

| Source schema version | Required content |
| --- | --- |
| `asset-management-timing-source/1.0` | Exact `run_id`, `plan_id`, `plan_sha256`, `status`, `started_at`, `first_draft_at`, `review_finished_at`, `stopped_at` from the assignment. |
| `asset-management-cost-source/1.0` | `charges` array. Each entry has exact `charge_id`, `attempt_ids`, `category`, `currency`, `basis`, `amount`; a referenced charge ID must appear exactly once. |
| `asset-management-cost-coverage/1.0` | Exact `run_id`, `complete: true`, and sorted `attempt_ids` covering every assignment attempt. |
| `asset-management-cost-usage/1.0` | Exact `charge_id`, decimal-string `quantity`, and named `unit`. |
| `asset-management-cost-rate/1.0` | Exact `charge_id`, decimal-string `amount_per_unit`, matching `unit` and `currency`. |
| `asset-management-token-source/1.0` | Exact `run_id`, integer-or-null `input` and `output` counts. |
| `asset-management-accessibility-session/1.0` | `observations` array containing each exact observation object except `session_evidence_id`, including task, tester, artifact, environment, time, result and observed behavior. |

Each source object includes its `schema_version`. Timing, coverage, token, usage
and rate objects have precisely the listed fields plus `schema_version`. The
checker only compares referenced cost lines and accessibility observations;
unrelated source content is not evaluated. Generic arithmetic helpers are imported
from `tools/insurance_empirical_metrics.py`; no Insurance professional workflow is
used. The record binds that file, this AM adapter, `acceptance_core.py` and
`asset_management_readiness_lib.py` by digest. Keep these repository tools
together; this evidence checker is not a standalone distributed skill package.

## Prepare, collect, assess

```sh
python3 tools/asset_management_empirical.py prepare \
  --package performance-composite-reviewer \
  --output /path/to/new-study/record.json
```

Use an installed AM package slug; repeat `--package` for a selected inventory.
Omit it to inventory all packages. The output's directory must exist. Prepare
creates package bindings and empty arrays without inventing observations. Fill a
new working copy under the agreed protocol; calculate `plan_sha256` with the
adapter's `plan_hash` helper after freezing plan fields. Preserve the original
manifest separately. Keep explicit unmapped or excluded workflows in the protocol.

```sh
python3 tools/asset_management_empirical.py assess \
  --record /path/to/new-study/record.json \
  --output-directory /path/to/new-study/assessment-001
python3 -m unittest discover -s tools -p 'test_asset_management_empirical.py'
```

The destination must be new. The command writes `assessment.json`, the supplied
`record.json` and `report.md`, rereads them, and rechecks evidence/package stability
before saving. JSON retains all expected assignments, original observations,
orphans and conflicts. Exit success means the assessment was written, not that
the evidence passed. Consult `empirical_evidence`, context/plan/assignment issues,
package bindings and individual task results. `institution_acceptance` remains
`not-established` and `deployment_authorized` remains false for every input.
The saved record preserves the original relative evidence references. Reassess
the original source record in its original evidence directory; moving only the
saved record does not move its supporting files.

`empirical-empty-record.json` and the
[current assessment](../acceptance-completion-2026-11-05/verified-empirical/assessment/report.md)
show the current absence of
institutional observations. They do not establish pilot completion. Remaining
pilot work depends on the institution supplying the agreed cases, sources,
runtime, cost telemetry, reviewers and real accessibility sessions. Broad
declared-case response evaluation is a separate acceptance workstream.
