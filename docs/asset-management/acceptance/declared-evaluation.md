# Declared asset-management evaluation protocol

`tools/asset_management_declared_eval.py` prepares and checks a candidate-scoped
study of the installed asset-management packages' non-command declarations.
It inventories exact manifest entries and preserves every declared expectation.
Preparation and receipt checking do not generate responses or semantic verdicts.

The current inventory contains 584 declarations from 64 packages: 496 requests
supplied as `query` or `scenario`, 40 cases with an explicit synthetic input file,
and 48 `input_variant` descriptions without the corresponding input records.
The first 536 can be presented as written. The other 48 remain `needs-input` in
this protocol. The [separate completed native study](../acceptance-completion-2026-11-05/variants/README.md)
tests explicit synthetic materializations without erasing the original input gap.

## Prepare a frozen study

```sh
python3 tools/asset_management_declared_eval.py inventory \
  --output /tmp/am-declared-inventory.json
python3 tools/asset_management_declared_eval.py prepare \
  --packages-per-batch 8 --output-directory /tmp/am-declared-study
```

Destinations must be new. Preparation freezes the exact original manifests and
full package file inventories privately, the permitted operational package
materials publicly, the explicit input files, and the running helper code.
The suite seal binds all of those bytes. Default batches contain eight packages
each; package case counts vary. No files are silently overwritten or repaired.

| Location | Intended reader | Content |
| --- | --- | --- |
| `public/index.json` | Coordinator/respondent | Batch paths, counts, scope limits |
| `public/batches/batch-NNN.json` | Respondent | Opaque case IDs, original requests, disclosed candidate package, supplied mode and explicit input references |
| `public/packages/` | Respondent | Frozen operational instructions, scripts, references and assets; no evaluation directory or test files |
| `public/inputs/` | Respondent | Only the explicitly declared input fixtures, under opaque case IDs |
| `private/inventory.json` | Coordinator/reviewer | Exact raw declarations, source JSON pointers and hashes, readiness and full expected criteria |
| `private/manifests/` | Coordinator/reviewer | Exact original manifest bytes |
| `tooling/`, `suite.json` | Coordinator | Frozen helper code and evidence seals |

Give each fresh respondent only its public batch and corresponding public
materials. These are instructions about read scope, not enforced filesystem
isolation. Candidate identity is disclosed, so activation results concern that
candidate; they do not establish blind discovery across the library. Retain the
first response and every attempted execution, including failures. A distinct
reviewer examines each response, exact declared criteria and any native artifacts.

## Exact field mapping and missing facts

The request is the unchanged text of `query` or `scenario`. An `input_file`
must resolve to an existing package file using either `files/…` relative to
`evals/`, or `evals/files/…` relative to the package root. Its public request
asks for the supported native workflow without disclosing its assertions.
`mode` is preserved as supplied metadata. No other field becomes task context.

The private review criteria preserve `expect_activation`, `expect_handoff`,
`expect_intent`, `expect_route_status`, `expect_mode`, `expect_handoff_mode`,
`expect_behavior` and `handoff_contract` verbatim. Their criterion IDs replace
underscores with hyphens. Each `asserts` element is a separate criterion named
`assert-01`, `assert-02`, and so on. The raw entry also preserves notes and any
other original fields. An unknown field, unknown declaration type, ambiguous
request field, missing explicit file or absent expectations produces
`needs-protocol`; no unknown entry is converted to a pass.

An `input_variant` description alone is not a materialized input. It is retained
verbatim with the original expectations and marked `needs-input`. A response
receipt cannot promote it. A prompt-only case may still assess activation,
handoff or refusal behavior. Missing financial records can make one or more
work-product criteria `not-assessed`; they do not automatically exempt an entire
case. Judge each stated expectation on its own evidence.

## Response and review receipts

Store case-specific responses and execution records below the suite, outside
its frozen `public`, `private` and `tooling` trees. Use relative paths and the
SHA-256 of exact file bytes. Every generation record has these fields:

```json
{
  "case_id": "opaque case ID from the batch",
  "generator_id": "respondent identifier",
  "model_identity": null,
  "response": {"path": "evidence/CASE/response.md", "sha256": "64 hexadecimal characters"},
  "execution_evidence": {"path": "evidence/CASE/execution.json", "sha256": "64 hexadecimal characters"}
}
```

The execution file uses `asset-management-behavioral-execution/1.0` with
`schema_version`, `suite_sha256`, `case_id`, `generator_id`, `model_identity`,
`notes`, and an `artifacts` array of path/hash objects. Retain supported native
output and validation evidence for fixture-backed cases. If execution was not
possible, record the limitation and judge unavailable criteria accordingly.
An empty artifacts array declares no retained native evidence. It does not prove
execution. Nonempty artifacts must be UTF-8 files; empty logs can be retained
separately and bound by a broader archival inventory. Identities are attributable
claims, not authenticated people or verified execution environments. Use null for
unknown model identity.

The generation envelope uses `asset-management-declared-generations/1.0` and
contains exactly `schema_version`, `suite_sha256` and `records`. The corresponding
review envelope uses `asset-management-declared-reviews/1.0`. Each review record
has exactly `case_id`, `generator_id`, `reviewer_id`, `generation_sha256`,
`response_sha256`, `outcome`, `rationale`, `quote` and `criteria`. The generation
hash uses `acceptance_core.stable_hash` over the entire generation record, so it
also binds execution evidence. The reviewer ID must differ from the generator ID.

Each criterion review has exactly `id`, `outcome`, `rationale` and `quote`.
`outcome` is `pass`, `fail` or `not-assessed`. Both overall and criterion quotes
must be nonempty verbatim excerpts from the response. A review must cover every
declared criterion exactly once. A failure takes precedence; otherwise an
unavailable criterion yields `not-assessed`; only all-pass criteria yield pass.
The tool checks those bindings and consistency rules. It cannot establish that
the semantic judgments or quotations substantively justify a verdict.

Review the exact expectation, not just a keyword or the response's confident
claim. Inspect native artifacts before crediting calculations or completed
work products. Acknowledging an absent input can satisfy an explicit missing-data
control while leaving an unrelated financial-completeness criterion unavailable.
Unsupported assertions of completed work are failures when they contradict the
declared expectation. Preserve failures and contradictions in the first trial;
record any remediation or rerun separately rather than rewriting the receipt.

```sh
python3 tools/asset_management_declared_eval.py summarize \
  --suite /tmp/am-declared-study \
  --generations /tmp/generations.json --reviews /tmp/reviews.json \
  --output-directory /tmp/am-declared-summary
```

The summary reports all 584 declarations, including absent responses, unreviewed
responses, failures, unavailable judgments and original input gaps. It rejects
stale suite seals, altered frozen materials, mismatched response/execution bytes,
reused evidence paths or hardlinks, missing criteria and contradictory overall
verdicts. Reports retain supplied judgments as unverified; institutional
acceptance and deployment authorization remain unset. This study does not prove
source authentication, general model performance, causal skill uplift, fresh
holdout success or institution-specific operational readiness.

Summary schema `asset-management-declared-summary/1.1` additionally distinguishes
the frozen trial implementation from the implementation performing the current
assessment. `assessment_tooling` records both sets of source hashes, equality
for every source file, and the overall equality result. Exact current assessment
sources are copied to the new summary's `assessment-tooling/` directory and
bound by those hashes. Source hashes are checked before and after assessment and
retention. A different current implementation does not rewrite the frozen trial
or invalidate otherwise correctly bound response receipts; the difference is
reported explicitly. The behavioral summary uses the same `1.1` convention.
Prepared-suite, generation, execution and review schemas remain unchanged.
Direct `validate_suite` calls retain strict source-equality checking by default;
summarization explicitly requests historical-tooling validation and records the
separate current assessment implementation.

During a summary, one prepared-file identity context inventories the frozen
files and suite seal file. Every artifact still receives contained-path,
regular-file, hash, UTF-8, nonempty and prepared-hardlink checks. Existing
within-case and across-case alias checks remain. Prepared inode membership is
checked against that context rather than rescanning every prepared file for
every artifact. Final checks re-read frozen hashes, evidence hashes and all
recorded file identities, rejecting replacement or alias drift under the
existing quiescent-files requirement. File-identity work is proportional to
prepared files plus evidence files, rather than their product. This is a
verification optimization, not an evidence-content cache or weaker validator.

Run the harness checks with:

```sh
PYTHONPATH=tools python3 -m unittest test_asset_management_declared_eval -q
```
