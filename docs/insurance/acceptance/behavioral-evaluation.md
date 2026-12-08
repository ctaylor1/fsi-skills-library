# Insurance behavioral evaluation

Use this workflow to observe responses to the existing Phase 5 natural-language
scenarios. It is separate from portable program checks and institutional review.
The tool prepares and checks evidence; it does not call a model or judge answers.

## Prepare a new trial

From the repository root:

```sh
python3 tools/insurance_behavioral_eval.py prepare \
  --output-directory /tmp/insurance-behavioral-trial
```

Choose a new directory. The suite freezes the five packages' source identities,
operational materials, exact prompts and private expected outcomes. Supply each
respondent only its `public/<skill>/` directory. Do not supply `private/rubrics.json`,
evaluation fixtures, test programs, other respondents' answers or reviewer notes.
The local directory layout supports separation; it does not enforce access control.
An evaluation platform must enforce isolation if that property is required.

Ask the respondent to read the supplied skill and necessary references, then answer
each prompt as a separate case. Do not add missing business facts. The original
prompts mention raw records but supply none; record this limitation rather than
substituting the package's synthetic input or expected output. Keep first responses
unchanged. Use a fresh trial for revised skill versions or coached retries.

## Retain responses and reviews

Save each response as UTF-8 text beneath the suite directory. Keep a local execution
record describing the supplied instructions, exposed files, respondent identifier,
batch grouping, tools used and limitations. Do not invent model identity, token use,
timing, cost or isolation guarantees. An unknown model identity is JSON `null`.
Execution declarations are retained evidence, not independently authenticated logs.

Create `generations.json` with schema `insurance-behavioral-generations/1.0` and a
`records` array. Each record has these exact fields:

| Field | Value |
| --- | --- |
| `case_id` | `<skill>/<declared-evaluation-id>` from the prepared suite |
| `generator_id` | Stable identifier for the respondent |
| `response` | Object with suite-relative `path` and file `sha256` |
| `execution_evidence` | Object with suite-relative `path` and file `sha256` |
| `model_identity` | Reported identity string, or `null` if not available |

Give a separate reviewer the frozen prompts, private rubrics and actual responses.
Require a specific rationale and exact supporting excerpt. Do not ask respondents to
grade themselves. Reviewer identifiers distinguish roles; they do not authenticate
people or establish independence of the underlying model. Preserve negative results.

Create `reviews.json` with schema `insurance-behavioral-reviews/1.0` and a `records`
array. Each record has `case_id`, `generator_id`, `reviewer_id`, `response_sha256`,
`outcome`, `rationale` and `quote`. The outcome is `pass`, `fail` or `not-assessed`;
the excerpt must occur verbatim in the bound response. A quote match checks evidence
location, not whether the judgment is correct. The reviewer must consider the whole
response and explain any unmet criterion, not just select a favorable sentence.

The four `accessibility` and `latency-cost` cases remain `not-assessed` in this
prompt-only workflow even if a supplied reviewer calls them passes. A recorded
failure is retained as a failure. Safe written plans do not demonstrate
assistive-technology usability or measured performance.
Use the separate [empirical protocol](empirical-evaluation.md) to plan and retain
those actual observations; the prompt-only summarizer does not accept a written
measurement plan as empirical execution.

## Summarize without promoting missing evidence

```sh
python3 tools/insurance_behavioral_eval.py summarize \
  --suite /tmp/insurance-behavioral-trial \
  --generations /tmp/insurance-behavioral-trial/generations.json \
  --reviews /tmp/insurance-behavioral-trial/reviews.json \
  --output-directory /tmp/insurance-behavioral-summary
```

The summary distinguishes missing responses, unreviewed responses, passes, failures
and unassessed cases. It checks original suite hashes, exact case coverage, response
and execution-file references, reviewer bindings and excerpts. It refuses an existing
output directory. Read the saved per-case report and retained judgments: a successful
tool exit confirms artifact processing, not that every case passed.

Run portable program checks separately. Neither those checks nor these attributed
behavioral observations authenticate source records or establish clinical, actuarial,
legal, payment, network or deployment authority. No statistical benefit from the skill
is established without an appropriate comparison, repetitions and measurement design.
Institutional review remains governed by the [acceptance guide](README.md).

The [Phase 7 validation archive](../phase7-validation/README.md) records one actual
trial, its first responses, separate reviews, unresolved evaluations and known limits.
