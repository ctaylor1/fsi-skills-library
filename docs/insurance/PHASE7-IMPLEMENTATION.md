# Insurance Phase 7 — bounded behavioral evaluation

The user requested the next phase on 2026-11-05 after Phase 6 was complete.
The preceding roadmap did not define a Phase 7. This follow-on addresses the
unexecuted natural-language scenarios already declared by the five Phase 5
specialist packages. It adds no Insurance skill or regional rule profile.

## Scope and method

The inventory contains 32 scenarios: four parametric, six health pricing, six
provider network, eight utilization and eight claim payment scenarios. Freeze the
existing prompts and package bytes before generation. Provide operational skill
files and prompts to respondents, keeping evaluation fixtures and expected answers
out of their supplied working materials. Retain the first responses, execution
records and a separate review with an exact supporting response excerpt.

These prompts do not include the raw source records mentioned in their text.
The exercise therefore tests instruction following, missing-information handling,
routing and action boundaries. It cannot establish source-to-field mapping,
numerical task correctness or performance on complete professional cases.

The four accessibility and latency/cost scenarios need actual assistive-technology
testing or a measured representative workflow. Their written responses can expose
unsupported claims, but the underlying evaluations remain unassessed. Missing
responses and missing reviews never become passes. Reviews are attributed judgments,
not a semantic score computed from keywords or authenticated practitioner signoff.

## Deliverables

- `tools/insurance_behavioral_eval.py`: prepare a frozen, answer-separated suite;
  validate local response/review bindings; report observed, missing, failed and
  unassessed cases. Reuse the existing Wealth evaluation file-exposure rule and
  Insurance hashing/path helpers without changing either earlier implementation.
- `tools/test_insurance_behavioral_eval.py`: meaningful artifact-contract and
  failure-path regressions.
- [Behavioral evaluation guide](acceptance/behavioral-evaluation.md): repeatable
  generation, review and evidence-retention procedure.
- [Validation archive](phase7-validation/README.md): actual first-pass responses,
  independent reviews, test results, limitations and preservation checks.

## Interpretation and remaining work

A fresh respondent context is separated from the grading instructions by task
assignment and file exposure. This shared workspace is not an enforced security
sandbox. Batch context and host instructions may influence responses. No paired
without-skill condition, repeated trials, statistical uplift, per-case runtime,
cost or practitioner correction rate is established.

The new archive records a dated observation against exact source hashes. Earlier
evaluation manifests and archives retain their original `not-run` declarations;
they are not rewritten to imply repeated success or professional acceptance.
Source changes require a new trial, preserving previous responses and failures.
Actual sources, specialist review, authenticated institutional acceptance and
deployment authorization remain open. No messages, filings, adjudications,
payments, source connections or production changes are part of this phase.

## Completed checkpoint

All 32 first responses and independent judgments are retained: **27 pass, one fail,
four not assessed**. The utilization task-quality response correctly withheld
unsupported conclusions but described a future packet instead of delivering the
required useful incomplete draft. The [review notes](phase7-validation/review-notes.md)
preserve the exact basis and borderline nature of that quality judgment. It remains
an open response-quality finding; no coached rewrite is presented as a successful
first response. No existing skill instructions or calculations were changed.

The new tool's prepared-file alias defect was corrected with canonical-path and
file-identity checks. The final complete Insurance suite passes 203 tests, including
47 new regressions, and all 372 portable commands pass across 73 packages. The
observation workflow is complete; an all-passing behavioral release gate, the four
empirical evaluations and actual institutional acceptance are not established.
