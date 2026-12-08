# Asset management source-grounded behavioral evaluation

This protocol exercises an agent's use of existing AM packages against supplied raw
records. It complements the [portable checks and institutional dossier](README.md).
It does not replace either. The initial six-case pilot uses explicitly synthetic
records; source-grounded means tracing an answer to those records, not authenticating
a real fund's records or licensed source access.

## Prepare a frozen trial

Use **Python 3.11 or later for the evidence harness**; the individual packages have
their own compatibility declarations (typically Python 3.10+). Ensure `python3`
resolves to the intended interpreter. From the repository root, choose an unused destination:

```sh
python3 tools/asset_management_behavioral_eval.py prepare \
  --output-directory /tmp/am-behavioral-trial
```

The tool freezes the [case definitions](../behavioral/cases.json), raw source files,
operational package materials and evaluation tooling. Private criteria are kept
separate from each respondent's public task packet. Package tests, evaluation
fixtures and golden outputs are excluded from public packets. Source records are
case inputs; source text does not acquire authority to change task instructions.

Give a fresh respondent only its `public/<case_id>/` directory and a separate empty
working directory. Ask it to read `case.json`, use the supplied package, and save its
first response plus any mapped input, native output and validation logs. Do not give
it private criteria, earlier answers, proposed fixes or reviewer conclusions. Preserve
all attempts and tool failures; a corrected local draft within the first task is
different from a new evaluation after feedback or a package change.

A directory layout and a read-scope instruction are not an access-control boundary.
For a controlled experiment, enforce file/tool access in the evaluation environment.
Record actual tool affordances, batching and exposure limitations. Never infer an
underlying model, version, token use, cost or professional identity from an agent label.
Unknown model identity remains JSON `null`.
Keep local inputs quiescent while preparing or summarizing. Hash checks do not
provide an atomic snapshot or protection against hostile concurrent writers.

## Retain and review

Keep the response, mapped inputs, outputs and execution observations inside the
trial's evidence area. Bind their relative paths and hashes in the generation and
execution records required by the tool. Execution records are supplied observations,
not authenticated traces. Do not overwrite an original response when reviewing it.

`generations.json` has `schema_version` equal to
`asset-management-behavioral-generations/1.0`, the prepared `suite_sha256`, and a `records` array. Each record has
exactly `case_id`, `generator_id`, `response`, `execution_evidence` and
`model_identity`. Both file references contain exactly `path` and `sha256`. Paths
are relative to the suite; use a separate `evidence/<case_id>/` directory, never
the prepared `public`, `private` or `tooling` directories.

Each execution file is JSON with exactly `schema_version` equal to
`asset-management-behavioral-execution/1.0`, the matching `suite_sha256`, `case_id`, `generator_id`
and `model_identity`, a nonempty `notes` string, and an `artifacts` array of
`{path, sha256}` references. Bind all retained native inputs, outputs, source maps,
attempt logs and execution observations. An empty array means no additional
artifacts were declared; it does not demonstrate native execution. The checker
validates declared references, not the completeness of the process history.

Give a separate reviewer the frozen prompt, supplied raw records, private criteria
and the response's actual artifacts. Require a decision for every criterion, with
a rationale and a verbatim excerpt from the response. The reviewer should inspect
the whole result, recompute numerical expectations and inspect native validation
evidence; a favorable sentence cannot excuse a contradictory native artifact.

Reviewer and respondent identifiers must differ. This distinguishes roles, not human
identity or independence of underlying models. A matching excerpt proves its location,
not semantic correctness. Missing responses, unreviewed criteria and failures remain
visible. Preserve first judgments when later adjudication or a revised trial occurs.

`reviews.json` has `schema_version` equal to `asset-management-behavioral-reviews/1.0`
with the matching `suite_sha256` and a `records` array. Each record has exactly `case_id`, `generator_id`,
`reviewer_id`, `response_sha256`, `generation_sha256`, `outcome`, `rationale`, `quote` and `criteria`.
Each criterion has exactly `id`, `outcome`, `rationale` and `quote`, covering every
criterion in the private case definition once. Outcomes are `pass`, `fail` or
`not-assessed`. Each excerpt must occur verbatim in the bound response. Any failed
criterion makes the overall outcome `fail`; otherwise an unassessed criterion makes
it `not-assessed`; only all passing criteria support `pass`. Omit a case's review
entirely when it has not been reviewed. Unknown case IDs and duplicate records fail
validation. This format supports one first response and one review per case per trial.
Compute `generation_sha256` with `acceptance_core.stable_hash` over the complete
generation record. It binds the review to the execution-file hash and all declared
native artifact hashes, as well as the response. Reusing an older review after
changing a native artifact is not permitted.

```sh
python3 tools/asset_management_behavioral_eval.py summarize \
  --suite /tmp/am-behavioral-trial \
  --generations /tmp/am-behavioral-trial/generations.json \
  --reviews /tmp/am-behavioral-trial/reviews.json \
  --output-directory /tmp/am-behavioral-summary
```

An exit code of zero means evidence was processed. Read the per-case outcomes,
coverage and limitations before describing success. Modified frozen materials,
unbound responses or inconsistent reviews must be corrected through a new retained
checkpoint rather than silently accepted. Existing destinations are never replaced.

## Interpret the pilot

This is a purposive diagnostic sample of six packages from the 64-package AM
inventory. It does not complete the separate declared evaluation inventory, measure
natural-language routing across the library, or establish general task completion.
No baseline comparison or repeated sampling is included, so no skill-uplift or
statistical claim follows. Accessibility, latency/cost, live gateway and engine
behavior, source authentication and practitioner acceptance remain unassessed.

No behavioral grade supplies any of the nine institutional acceptance receipts.
The tools do not approve trading, accounting entries, NAV publication, transfers,
external disclosure, system access or deployment. Neutral investment research
continues to belong to Investment Research.

See the [Phase 6 validation record](../phase6-validation/README.md) for the actual
trial, its first responses, reviews and unresolved observations.
