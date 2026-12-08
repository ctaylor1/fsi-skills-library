# Wealth management P10: specialist gap closure

Date: 2026-11-08, America/New_York.

Status: both specified specialist gaps are closed within the bounded methods below.
All four scenario handoffs have independent field, draft and folder reviews.
Archive portability is recorded separately after sealing.

## What changed

**Portfolio rebalancing, 0.3.0.** The existing skill now reconciles each original
lot's opening, selected and remaining quantity, unadjusted basis and quoted value.
It preserves fully disposed lots, signed sale economics, fees at trade level and
the separate identity of proposed purchases. A proposed purchase has no invented
custodian lot ID or posted tax basis. Reconciliation qualifications distinguish
missing evidence and position/lot basis disagreement. Cumulative allocation uses
eight decimal places with explicit half-up rounding and a full-disposal residual.
The original P4 example now shows 40 retained shares, USD 2,800 remaining basis,
a separate 150-share proposed purchase and a USD 1,210 net sale loss. Cash,
settlement timing and original issues remain unchanged.

**Wealth lending and liquidity, 0.2.0.** A separate loan-level maturity assessment
now reports interest-only principal and its supplied-resource gap beyond the
monthly projection. The retained P4 case has USD 40,000 principal due after a
24-month term, outside its 12-month projection; its principal-only gap is now
visible. The original in-horizon diagnostic remains explicitly scoped to that
horizon. Unknown calendar dates and final charges remain unknown.

An optional dated resource review tests supplied amounts, reservations,
encumbrance, availability windows, completeness and overlap. It excludes late,
conditional, reused and assumed future funding. A dated inventory replaces the
earlier scalar rather than adding to it. Principal coverage and total-payment
coverage are distinct: the fresh dated scenario has USD 25,000 eligible resources,
zero principal gap and a USD 1,700 gap after supplied final charges. This is a
bounded supplied-term assessment, not a future cash-flow projection or an
authenticated payoff statement.

Both skills now carry the existing portable field, audience, draft and folder
controls. No skill was removed. Catalog changes are limited to the two versions
and their override records; the portfolio remains 400 packages.

## Evaluation evidence

- Four independently authored public scenarios and private ten-item rubrics were
  frozen before implementation inspection. Two separate peer writers used the
  public packets and current skills, without the private answers. Actual model
  actor roles and prior involvement are disclosed; this is neither a blind
  institutional study nor a measured quality-uplift experiment.
- Independent native evaluation passed 282 assertions across the main cases and
  32 adverse variants. Of those variants, 31 pass bounded native/control checks;
  one deliberately demonstrates a source-attribution mismatch that arithmetic
  validation cannot detect. That case remains a semantic review responsibility,
  not a claimed automatic clearance. Source-instruction testing was deterministic,
  not a fresh adversarial model experiment.
- Original-versus-current runs preserve all six input snapshots, existing cash,
  NAV and loan-service economics. The unchanged tax package reproduces its
  original outputs exactly. A portable copy of all 674 pre-change source files
  reproduces all six baseline native outputs byte for byte.
- Two actual rebalancer-to-tax chains reconcile downstream gains and cash to
  each upstream trade, preserve supplied allocation fees and retain original
  issues, owners and due dates. New native findings retain their originating
  artifact. No calculation resolves a business concern or authorizes an action.
- Four substantive internal reports pass through distinct field, actual-draft
  and final-folder reviewers. The selected versions and exact final counts are
  bound by the [handoff summary](p10/results/handoff-summary.json): 1,156 reviewed
  fields, 242 derived values, 20 explicit unknowns, 48 final files and 20 blocked
  altered-file checks. All 40 selected semantic rubric cells pass. Retained MAT02
  v1 scored 9/10 for ambiguous shortfall wording; v2 fixes that issue.
- The broad wealth suite passed all 670 tests, including five final-report
  regression checks. All 178 native evaluation entries and 27 wealth package
  structural checks passed. Portable copies match in 13 quality packages
  (104 files) and all 26 common-contract packages.
- The eight earlier P9 scenarios replayed independently of the new writer work:
  all 216 files in 18 report folders reproduced exactly and all 90 altered-file
  checks were blocked. All 1,363 protected historical wealth files remain intact.

See the [results index](p10/results/README.md) for original failures, source-bound
reviews, commands and hashes. Archive extraction and replay are separate
post-seal records; consult [archive readback](p10/results/archive-readback.json)
and [final readback](p10/results/final-readback.json) for their observed status.
The combined archive is restricted operator evaluation evidence, not an attachment
cleared for any report recipient. Local declarations do not enforce storage access.

## Corrections and limits

Review caught a new lot-bridge qualification inconsistency when position basis
disagreed with its lots; the corrected bridge no longer claims complete basis
reconciliation. Maturity overlap exclusions now include the actual matched-source
dependencies. An old P5 coverage test was bound to its original scenario scope
instead of the expanding portable-package list. Initial environment, evaluator
recording and catalog-update failures are preserved separately. Report revisions
improve plain-row readability and explicitly identify an immediate funding
shortfall; review-record corrections preserve the unreviewed producer proposals.

The generic host skill checker rejects the repository's preexisting `compatibility`
frontmatter. Repository validation accepts it; no unsupported host-compatibility
claim is made. The ambient linter reported 25 style suggestions; isolated
correctness checks pass. Those style suggestions are not financial defects or
new acceptance gates. Neither result is presented as a passing ambient/host check.

This phase does not add executed trade reconciliation, legal basis posting,
corporate-action accounting, inferred future amortization or dates, tax-law
conclusions, a financing recommendation, or deployed permission enforcement.
Source citation, deterministic reconstruction and model review do not authenticate
source truth or confer qualified professional approval.

## Work remaining

The definitive quantified inventory is [remaining work](p10/results/remaining-work.json).
The requested two specialist areas are tracked separately from four existing
acceptance/deployment workstreams: qualified advisor/control-owner acceptance;
authenticated sources, reviewers and permissions; enforced storage/delivery
access; and wider routing, institutional and runtime validation.

With these two newly exercised practitioners, direct scenario coverage spans
13 of the 27 practitioner skills in the P8–P10 comparison scope. Fourteen remain
outside that specific coverage; this is not a claim that they have never been
tested. The wealth router is excluded from the practitioner denominator and the
cross-domain investment-manager reviewer is included. These counts overlap and
are not additive effort estimates. Synthetic case follow-ups remain unresolved
by design; completing technical review does not complete client work.

Professional acceptance is not established. No trade, borrowing, system write,
external delivery or deployment approval occurred.
