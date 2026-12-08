# Check empirical evidence locally

Use the checker to reconcile supplied records with the empirical protocol's expected
coverage. It never runs the model, a viewer, assistive technology or an external
workflow. Actual study execution remains with the accountable owners described in
the [empirical protocol](empirical-evaluation.md).

## Prepare the record

Start with the [empty machine template](empirical-observations-template.json) and
read the [exact input contract](empirical-observations-contract.md). This is a new
machine-readable format. The older human-maintained run form cannot be passed directly
to the checker or silently upgraded by renaming its version.

The [synthetic example](../phase9-validation/synthetic-input/record.json) illustrates
populated rows. Its sources and observations are fictional; replace them with the
actual study records and bindings rather than treating the example as evidence.

Supply the actual scoped protocol, package digests, source files and reviewer
assertions. Record expected paired assignments and eligible review items before
observations are collected. Describe each required accessibility task/configuration.
Keep failures, missing observations, retries and separate retests in their own rows;
do not replace a failed first attempt with the latest successful one.

Evidence files live beneath the input JSON's directory. Reference a regular local
file with its SHA-256 and a precise locator. Files are read and hashed locally; their
bodies are not copied into the report. The record itself is retained, so apply the
actual institution's access and retention rules to it and the output directory.
The checker verifies byte identity, not whether a passage supports a supplied number.

Get each package's current `content_sha256` from a current readiness dossier's
`snapshot.json`; it must correspond to the selected repository. Use exact decimal
strings for supplied charges/credits, explicit-zone timestamps and null for unknown
values. Do not use JSON floats, estimates disguised as billed charges, current prices
for historical usage, or a partial observed denominator in place of the frozen plan.

## Run and inspect

From the repository root with Python 3.10 or later:

```sh
python3 -B tools/check_insurance_empirical.py \
  --record /path/to/study/observations.json \
  --output-directory /tmp/insurance-empirical-review
```

Choose a new destination each time. Existing files/directories are refused. The
checker uses the standard library and preserves the original record, supported
measures and unresolved dependencies. Malformed contracts fail; well-formed but
incomplete evidence produces a review report with missing or withheld results.
A successful process exit means the report was created and read back, not that the
empirical tests or release gates passed.

The evaluation summary uses these evidence states:

| State | Meaning |
| --- | --- |
| `not-supplied` | No plan for this declared evaluation was supplied. |
| `incomplete-or-unresolved` | Required coverage, source bindings or consistent observations are missing. |
| `recorded-failure` | Accessibility observations include a supplied failure; later passes do not erase it. |
| `recorded-noncompletion` | Performance records retain failed, cancelled, timed-out or unfinished assignments. |
| `synthetic-only` | Internally consistent fictional inputs exercise the checker only. |
| `supplied-observations-unverified` | Complete assertions labeled institutional were supplied; their truth and authority remain unverified. |

Read the assignment/task rows and issues as well as the summary. A noncompleted run
with unresolved dependencies is summarized as `incomplete-or-unresolved`, retaining
its supplied status in those rows. None of these states grants acceptance.

Inspect per-assignment results before reading a comparison. Missing, failed,
cancelled, timed-out and unfinished assignments remain part of expected coverage.
Censored elapsed time is not completed cycle time. Complete supported correction
reviews produce an exact numerator and denominator; incomplete or empty eligible
inventories have no rate. Costs are supplied net charges/credits within one declared
currency and basis; incomplete coverage or duplicate/conflicting economic identities
withhold the affected total. Paired differences are descriptive, not causal uplift.

Accessibility results describe the coverage and consistency of supplied task
observations. A supplied pass, named tester, session record or matching hash does not
prove that an actual session occurred. Multiple observations within one task/stage
need reconciliation; a later passing assertion does not silently erase a failure.

The report always leaves institutional acceptance unestablished and deployment
unauthorized. Synthetic and unknown evidence cannot complete the four real empirical
evaluations. The [Phase 9 validation record](../phase9-validation/README.md) shows the
bounded software checks and remaining acceptance work.
