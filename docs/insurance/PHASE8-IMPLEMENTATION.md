# Insurance Phase 8 — incomplete drafts and empirical test preparation

The next-phase request on 2026-11-05 follows the retained Phase 7 utilization
draft-delivery finding and four unassessed empirical evaluations. This phase makes
a narrow skill correction, independently retests behavior and prepares an actual
measurement protocol. It adds no new Insurance package or adopted clinical rule.

## Skill correction

`health-utilization-review-packager` v0.1.1 now delivers a current useful incomplete
draft when records are missing or incompatible. The draft identifies supplied facts,
missing context/evidence, withheld dependent clock outputs and concrete owner
questions. It respects a request for a concise format and does not create empty
criterion rows merely to fill a table. A source request can accompany the draft;
an offer to prepare one later is not the work product.

Native processing remains conditional on actual required input. A narrative gap
review must not be labeled a valid native artifact or claim that validators ran
without input. Existing schemas, calculations, clinical ownership and no-action
boundaries remain unchanged. The patch version is retained in the catalog, CSV,
approved override and addition record so later catalog regeneration preserves it.
This does not reconcile the external source workbook.

Two additional behavioral cases exercise a requested short paragraph with no case
files and a partial synthetic intake containing conflicting urgency assertions.
They test format flexibility, preservation of supported facts/source locators and
withholding dependent conclusions. The original 32 prompts and expectations are
unchanged; the new trial therefore has 34 cases. Responses and judgments are retained
separately from the Phase 7 failure, with no coaching or replacement of old responses.

## Empirical evaluation preparation

The [operator protocol](acceptance/empirical-evaluation.md) and
[empty run record](acceptance/empirical-run-template.json) define actual accessibility
tasks, viewer/assistive-technology evidence, matched baseline/assisted timing, complete
failure/retry coverage, source-bound cost accounting and a predeclared correction
denominator. They distinguish first drafts, revisions and retests and retain unknown
measurements. The record is human-maintained, not a new validated native schema.

The protocol points to the existing Operations Performance Analyzer with explicit
receiver-native mapping limits. It does not duplicate that professional capability
or infer that the new record can be submitted directly to its validator.

No actual assistive-technology session, representative benchmark, reviewer correction
study or provider billing evidence was supplied. All four empirical evaluations
remain unassessed. Protocol preparation and behavioral responses to measurement
requests are not successful executions of those evaluations.

## Portable evaluation compatibility

Concurrent shared tooling work moved evidence helpers into `acceptance_core.py`.
The behavioral suite now freezes and binds that actual dependency as well as its
existing tool files. Three new regressions verify isolated copied-tool execution,
rejection of a missing dependency and rejection of a changed dependency even if a
snapshot seal is regenerated. The shared helper implementation itself is preserved.

See [validation and actual observed outcomes](phase8-validation/README.md). Fresh
contexts, file separation and quoted review evidence provide bounded observations;
they do not authenticate model identity, runtime isolation, source truth or
professional/institutional acceptance. Earlier archives remain historical records.

## Completed checkpoint

The independent 34-case review records **30 pass, zero fail and four not assessed**.
The original utilization task-quality case and both added cases passed this fresh
observation. The Phase 7 failure remains preserved; this is neither a rewritten
first response nor evidence of general or causal performance improvement.

All 207 Insurance repository tests and 372 portable commands pass. Independent
protocol review found and verified repairs to repeatable measurement scopes and
cross-package case/pair identities. The empirical tests themselves remain unexecuted.
The refreshed [readiness dossier](phase8-validation/dossier/report.md) matches current
software evidence and retains all missing institutional review records.
