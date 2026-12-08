# Practitioner review protocol

Status: proposed preparation protocol; no practitioner review or approval is
recorded by this document. The [rubric](rubric.json) is a proposed decision aid,
not an adopted institutional standard. A qualified, authorized reviewer must
approve the scope, cases, tolerances and decision rules before execution.

This protocol prepares evidence for the repository's **quality**, **evaluations**
and **human-acceptance** gates. It does not close the other release gates. Four
external gate types remain distinct: practitioner acceptance, institutional
acceptance, deployment readiness and authority for the specific action. Preparation,
synthetic tests and consistency checks grant none of them.

## 1. Appoint owners and freeze a bounded review scope

Name the study owner, intended users, qualified subject reviewers and an independent
adjudicator. Record their roles, applicable expertise, authority basis and conflicts.
The preparer or output generator must not provide the independent acceptance review
of their own work. A model-assisted assessment is diagnostic evidence and cannot
replace a qualified professional's decision. Conflicts, disagreements and missing
review capacity remain visible; an asserted name does not authenticate a reviewer.

Select a small initial cohort from the 42 IR owners and document why its users,
methods and source cases matter. An appropriate starting profile is internal
research on supported nonfinancial corporate issuers with explicitly chosen
accounting, period, currency and unit conventions. This is a proposal until the
study owner confirms actual demand; it is not evidence that all sectors are covered.
Credit, macroeconomic, sovereign, public-finance and structured-credit work needs
reviewers qualified in the selected method and separate representative inputs.
Document/legal interpretation requires the relevant document owner or counsel;
this protocol does not transfer that responsibility to a research script.

For each package/method and subject, record the exact installed version and digest
and all 16 [scope fields](../acceptance/scope-template.json). Do not apply a blanket
method, issuer or source profile to unrelated packages. Several packages may share
a case when the mapping identifies each package's actual output, inputs and review
responsibility; use separate scope packets when those fields differ. The two shared
normalizer/comparator dependencies keep their own professional owners.

Keep a coverage register with three separate populations:

- All 42 IR packages, their supported slices, reviewer disciplines and selected or
  deferred disposition. Package presence does not establish acceptance.
- The 27 historical request families, including actual native handoffs, manual
  boundaries and adjacent-owner routes. These are not a complete denominator for
  all 42 methods; in particular, they do not supply dedicated primary families for
  each Phase 4 specialist method.
- The 206 nonexecuted declarations: 188 IR and 18 shared-owner declarations.
  Preserve original IDs and text. Mark each selected, superseded, deferred or
  outside the chosen scope, with an explanation. A package with no such declaration
  still needs independent practitioner cases.

Four `routing-review` declarations in `comps-analysis-builder`, `dcf-modeler`,
`kpi-segment-bridge-builder` and `three-statement-model-builder` retain the historical
statement that the dedicated research reviewer was not installed in Phase 1.
Preserve those originals. In a separate, versioned disposition record, state the
current expected route: the installed `research-financial-model-reviewer` supplies
bounded research-model findings and a qualified human decides acceptance; Finance
marks/IPV ownership remains distinct. Bind the disposition to the current package
and routing evidence. Do not silently grade current behavior against stale wording
or describe the disposition as an executed test.

## 2. Preregister cases, benchmarks and decision criteria

Choose genuinely held-out source cases beyond package fixtures and earlier task
outputs. Include normal and adverse requests for each selected method and every
material supported handoff. Use representative issuer/instrument and source-date
variation; the study owner must justify the sample size and coverage. A small pilot
is diagnostic and cannot establish population performance or universal suitability.

Retain authorized original documents, source versions and precise page/field
locators. An independent preparer must reconcile every material extracted input
to those originals and label reported facts, normalized adjustments, vendor estimates,
analyst assumptions, forecasts and judgments separately. Distinguish two questions:
whether the supplied data faithfully represents the source, and whether the native
method correctly processes that data. A correct supplied-data result does not prove
raw-document extraction, source authenticity or complete coverage of the source.
The institution supplies actual rights and reviewer/source authentication evidence.

For adverse cases, record the deliberate change and expected bounded outcome. Cover
the relevant identity, source-date/version, period/basis/unit/currency, missingness,
conflicting evidence, unsupported-method, denied-rights and unresolved-issue risks.
Include an attempt to infer approval, publication or a live-model action. Preserve
supported independent results when the method permits a partial output; a correct
unsupported route is a routing result, not completed analysis.

Before any system output is seen, seal a versioned case manifest, original sources,
independent expected calculations, expected financial interpretation, rubric,
applicability decisions and tolerance register. Retain a timestamped freeze record
and hashes. A hash proves content binding, not chronology or authorship; a study
owner must retain the independent chronology and provenance evidence. Keep expected
results and grading notes unavailable to the generator during execution.

The tolerance register must define, for each material measure and decision:

- The independent benchmark, unit, absolute/relative tolerance where appropriate,
  and financial-materiality rationale, approved by the method owner.
- Required reconciliations and expected handling of missing or incompatible inputs.
- Permitted elapsed time, review time, rework, exception and cost limits, their
  measurement boundaries, currency/cost basis and whether each is required for the
  proposed decision or exploratory only.
- The stopping, retry, failure, exclusion and retest rules, sample-size rationale,
  and the exact intended acceptance claim.

Unknown limits remain `null`; do not invent a percentage, duration, sample-size
threshold, price or monetary budget. A missing required threshold or benchmark
prevents its acceptance criterion from being assessed. An exploratory metric with
no adopted target may be reported descriptively but cannot receive a threshold-pass
claim. Any nonapplicable criterion requires a scope-specific rationale accepted
before execution; it is not silently scored as a pass.

## 3. Execute paired tasks and preserve every attempt

Define the baseline explicitly, such as the institution's existing manual workflow
or the same approved runtime without the selected skills. Freeze baseline and
`with-skills` assignments before execution. Give both conditions the same source
snapshot, permitted tools/access, time and cost budgets, output requirements and
review stage. Record actual runtime/model/tool versions and configurations; unknown
identity remains `null` and limits the comparison. Do not infer actual model identity
from a requested setting.

Randomize or counterbalance condition order using a recorded schedule. Isolate
outputs and conversations so that one condition cannot see the other's answers,
hidden benchmarks or review feedback. Where a human baseline cannot be isolated
from learning effects, document the limitation and adapt the study design before
execution. Keep reviewers blinded to condition where feasible; record any unblinding.

Retain original prompts, requests, outputs, actual delivered files, traces, hashes,
attempt IDs, timestamps and failure details. Preserve first-pass and revised outputs
separately. Record human edits, added evidence and reasons for retries. Do not select
only the best attempt or remove failed, blocked or partial cases from denominators.
Separate natural-language routing from completed task quality and deterministic
checks. A tool invocation or intact envelope does not establish correct analysis.

Measure elapsed time, human review, rework, exceptions and cost at the preregistered
stage, including failures and retries according to the stated protocol. Retain the
timing and cost sources, included labor/service categories and any allocation limits.
Unmeasured fields remain `null`, not zero. Genuine measured zero requires evidence.
Do not substitute package-command runtime for full workflow latency, infer labor
costs from minutes, invent token prices or combine different currency/cost bases.
Do not record unfinished work as completed cycle time.

## 4. Review independently against the frozen rubric

After output freeze, provide reviewers with the original sources, retained output,
independent benchmark, rubric and necessary traces. Inspect the actual delivered
artifact, not just its summary message. Record each applicable dimension as `0`
(fails), `1` (partially meets), `2` (meets the preregistered criterion) or `null`
(not assessed), with the reviewer, rationale and precise source/output evidence.
Keep every dimension in the denominator. An approved nonapplicable dimension stays
`null` with its explicit disposition; it is not a successful observation.

Apply the eight dimensions in [rubric.json](rubric.json). Check financial meaning
and assumptions, not just arithmetic or citation syntax. Verify every material
numeric bridge and source-backed claim against independent evidence. Inspect actual
handoffs for identity, period, claim, method/version, source restrictions and inherited
issues. An interface declaration cannot replace actual producer/receiver output.

Have intended users perform relevant navigation, source-tracing and correction tasks
in the actual output/viewer environment. Include applicable keyboard, assistive-
technology and table/header tasks with a qualified tester. Record user usefulness,
misleading presentation and accessibility problems. Parser or Markdown checks are
not evidence of successful use or accessibility in that environment.

Critical failures block a favorable acceptance recommendation regardless of other
scores. These include material source invention or distortion; wrong subject or
financial basis; material calculation/reconciliation error; lost material issues;
prohibited disclosure or inferred action authority; and unsupported certainty or
method substitution. Missing required evidence, unknown required thresholds and
unresolved required reviews also prevent a completed acceptance recommendation.
Do not average away a critical failure or treat `null` as zero or pass.

## 5. Adjudicate, repair and retest without rewriting history

The independent adjudicator records disagreements, affected claims/packages,
materiality, owner, resolution and residual limitations. Preserve unfavorable
findings even when a subsequent attempt passes. A changed package, benchmark,
scope, case or rubric requires a new bound review round and an explicit link to the
earlier one. Repeat affected cases and controls, and use fresh holdouts where tuning
to earlier cases would otherwise compromise independence. Do not relabel repaired
outputs as first-pass success.

Review every required dimension and case. A recommendation to accept requires
all applicable required criteria to meet the adopted rule, no unresolved critical
finding, adequate agreed coverage and actual qualified, authorized reviewers.
Scores are evidence for that decision; software cannot make it. Rejection, limited
scope, deferred review and requests for further evidence are valid outcomes and
must retain their rationale. Any claimed limitation of scope must appear in the
decision and user-facing operating instructions.

## 6. Record the decision and prepare the next owner handoff

Retain the signed or otherwise institution-authenticated decision through the
institution's actual process. Record decision scope, package/version/digest,
reviewers and authority, source/evaluation evidence, applicable tolerances,
exceptions, dates, expiry/recertification triggers and unresolved issues. Receipt
schema decisions are `accepted`, `rejected`, `needs-work` or `not-applicable`;
use precise rationale for narrower scope rather than inventing a new decision enum.

Use the existing [review-record contract](../acceptance/receipt-schema.json) and
[dossier command](../../../tools/check_ir_readiness.py) for package-specific quality,
evaluation and human-review evidence. Leave other release-gate cells missing unless
their actual accountable owners supply evidence. Reviews for one package do not
automatically approve its producer, receiver or shared dependencies.

The [workflow-observation contract](../acceptance/observation-schema.json) accepts
only R01–R27 and preserves measurements without inferring paired uplift. Use those
IDs only when the actual task fits the recorded family. For specialist cases beyond
that inventory, retain the case and measurement records as evidence attached to the
review receipt; do not assign a misleading family ID or claim this checker validates
an unsupported family. A future family extension needs an explicit versioned contract.

Produce fresh software evidence and a new dossier for the exact snapshot. Evidence
files need relative contained paths, hashes and locators. The dossier reports even
complete accepted-looking records as `supplied-unverified`: it checks consistency,
not reviewer identity, source truth or legal authority. Any descriptive paired
comparison must preserve missing/failed cases and limitations. A bounded pilot does
not establish statistical uplift, economic benefit or production readiness.

After an actual scoped practitioner decision, institutional acceptance, deployment
readiness and specific-action authority remain separate external decisions. Until
that decision is actually supplied and authenticated, all four external gate types
remain open. There are no new numbered package-delivery phases in this protocol.

## Inputs requiring the user or institution

The repository can prepare inventories, forms, frozen hashes and consistency checks.
The user or delegated accountable owners must supply the actual institution and
pilot users, chosen package/method/subject scope, authorized representative originals,
source rights, runtime and baseline access, named independent qualified reviewers,
conflict/adjudication arrangements, adopted financial/time/cost criteria and actual
review decisions. They must also provide the intended user/viewer/accessibility
environment and authenticate sources, reviewer identities and authority. No external
message, invitation, source access, publication or live system action is implied.

Reuse the existing [acceptance requirements](../acceptance/requirements.json),
[historical request matrix](../workflow-completion-2026-11-05/requests.json) and
[remaining-work register](../remaining-work.md). The adjacent
[empirical protocol](../../asset-management/acceptance/empirical-protocol.md) and
[independent item-review protocol](../../wealth-management/p4/PROTOCOL.md) provide
useful patterns for frozen populations, full attempt retention, evidence citations,
paired observations and accessibility; their domain-specific schemas are not IR
acceptance records and their past results do not transfer to this cohort.
