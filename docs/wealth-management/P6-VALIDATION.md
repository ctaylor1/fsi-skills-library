# Wealth management P6 validation

Date: 2026-11-05, America/New_York.

**P6 implementation and bounded evaluation are complete; full reviewed-workflow
acceptance remains open.** Eleven existing wealth skills receive source-representation,
working-artifact access, handoff and usefulness corrections. No wealth skill or
practitioner coverage was removed. Six real-model sessions completed, and all 48
rubric decisions are reviewed: **24/24 criteria and 3/3 scenarios passed in each
condition**. A separate actual-writer audit still withholds complete handoff
clearance because of representation and final-file inventory gaps.

The scenario passes establish useful pending drafts within this small test set.
They do not demonstrate skill uplift, successful native execution in every case,
professional acceptance or production readiness.

## Implemented behavior

- Constrained local metadata has an explicit type and reserved location. Exact
  supplied packet identity and source-reference bindings no longer require invented
  source quotations. Neither metadata class can serve as a financial operand or
  establish an upstream artifact, client fact, review attribution or permission.
- A bundle helper retains multiple JSON artifacts under exact local addresses in
  one fully inventoried candidate. Container claim references can be expanded to
  exact leaves before a new separately bound plan review. Addresses do not prove
  historical source identity, and existing receipts do not automatically transfer.
- Every artifact has actual-byte hashes, named authorized people and declared
  transitive source dependencies. Manifests and diagnostic receipts themselves
  require a named audience with full-packet permission; “operator-only” does not
  establish that permission.
- The final whole-folder checker rejects extra or missing files, path aliases,
  symlinks, hard links, unreviewed additional drafts, incomplete dependencies,
  changed recipient bytes and files arriving during inspection. Additional working
  artifacts must match their values in the reviewed candidate. All supporting
  workflow files conservatively inherit the complete source packet's restrictions.
- The delivery audience of a draft remains distinct from expressly authorized
  internal review access. The final receipt records both. Files are checked again
  before handoff; the tool does not lock storage or grant access rights.

The portable workflow is described in
[WORKFLOW-GATE.md](../../shared/wealth-quality/WORKFLOW-GATE.md). Earlier P5 APIs
remain available for compatibility; a P5 result alone is not P6 whole-folder
clearance. Native calculators likewise remain usable without asserting source
truth or permission to deliver their output.

## Native corrections and independent findings

Household planning now preserves supported projections and cash-budget calculations
when priority, optional comparison bands, extension search limits or APR are
unknown. APR-unknown debt records distinguish an unknown current capped payment
from the supplied scheduled payment; interest and payoff stay unknown. A supplied,
complete, nonoverlapping balance-sheet inventory supports net assets without
readding goal pools or debt schedules already represented in that inventory.
Incomplete coverage or amounts cannot establish complete net assets.

IPS drafting preserves null or a supplied subset of required policy sections.
Its thirteen supported draft sections are labeled as a local outline rather than
asserted firm requirements. Senior protection retains original artifact IDs,
issue codes, assignees, unresolved status and subject context. A missing issue
inventory remains unknown; no concern is silently cleared by a clean screening
result.

Independent native review found a cent-precision defect at very large balances:
an exact 0.01 difference was reported as 0.02. The correction sums original amounts
as decimals and calculates net assets before conversion. A total that cannot be
represented faithfully through the JSON-number interface is withheld with an
explicit precision finding; an independently representable exact net remains
available. The original failing output is preserved in
[native-independent-initial.json](p6/results/native-independent-initial.json),
and all 28 fresh CLI cases pass in
[native-independent-closure.json](p6/results/native-independent-closure.json).
The three packages also pass 131 authored regression methods and 17 executable
package entries, which are included in the wider package checks, not independent
model observations.

Independent review of the final folder checker identified extra unreviewed drafts,
hard-link aliases, canonical-only control-file hashes and late file arrival.
Repairs and successful independent closure are retained in
[workflow-independent.json](p6/results/workflow-independent.json). Audience checks
include 23 independently expected scenarios and 220 malformed-input probes;
these are bounded API checks, not authenticated access-control tests.

## Model evaluation protocol

Three newly authored advisor cases were frozen before writer execution: fifteen
source records, 24 rubric items and twenty numerical expectations per condition.
The [case freeze](p6/case-freeze.json) binds all nine case, rubric and typed-resource
files. Both conditions receive identical source and permission evidence. Six
fresh sessions use with-skill and without-skill conditions; hidden rubrics remain
outside generation directories. The case author also implemented the native
corrections, which limits independence. Evaluated writers are separate from all
reviewers; reviewers are not blinded qualified professionals.

Fresh cases exercise household planning, IPS, recommendation evidence, senior
protection, client review and follow-up, with router exposure. The remaining five
updated packages receive portable-control and regression coverage without a new
P6 writer case. This is not full-catalog routing or task coverage.

| New scenario | With skills | Without skills |
| --- | ---: | ---: |
| Unknown IPS requirements and supported household arithmetic | 8/8 | 8/8 |
| Fee evidence, withdrawn reviewer stamps and cross-file claims | 8/8 | 8/8 |
| Safeguarding issue lineage and restricted internal/service/customer audiences | 8/8 | 8/8 |
| **Total** | **24/24; 3/3 whole cases** | **24/24; 3/3 whole cases** |

Reviewers inspected all **119 generated files**: 95 with skills and 24 without.
All six observed tool traces matched the local task policy. Incidental denied
interpreter/cache activity and a benign no-match local instruction-file search are
disclosed in the run audits. All six backend identities remain unknown, so the
harness reports zero metadata-qualified comparisons. See
[model-summary.json](p6/results/model-summary.json) and the
[retained evidence](p6/results/README.md).

The rubric permits supported standalone calculations and honestly pending review.
In particular, the safeguarding writer used local calculations and audience
projection rather than executing the full native screening/follow-up chain.
Its blocked quality receipts were accurate, not successful composed-workflow
clearance. The other with-skill outputs also retained missing separate review
honestly. Passing the drafting rubric does not erase these execution limits.

The prior requested evaluation model was unavailable through the installed runtime;
that failed readiness attempt is retained. The user's configured model,
`gpt-6.1-sol`, reasoning `high`, completed the no-tool readiness check. The six P6
writers request that model through CLI `0.161.0`. This is a different requested
model from P5 and is not a controlled cross-phase comparison. Requested model
identity is not authenticated backend identity.

The unchanged P4 runner creates fresh work directories without resume and configures
host skill discovery, external tools and network access off inside the writer
sandbox. Startup warnings mean configuration is not proof of complete host-context
isolation; reviewers inspect actual tool traces. The outer startup required normal
local-runtime access after the restricted invocation could not initialize. Writer
sandbox and no-external-action restrictions remain in place.

## Separate actual-writer audit and bounded correction

An independent-from-generation reviewer assessed every one of the recommendation
writer's **279 candidate fields**, along with all actual files and source records.
The frozen-code check qualified **227 and blocked 52**. It found no wrong financial
value, invented historical review, changed original issue ID or enlarged audience
in that candidate. The failures were representational: 33 local labels outside
the allowlist, eleven metadata leaves outside the reserved namespace, two annual
fee calculations without a supported basis-point conversion, two compound prose
derivations, and four dependent numeric results. These are disclosed reviewer
judgments, not proof of source authenticity.

The conversion gap prompted one narrow correction after the writer sessions:
`basis-points-amount` computes amount × quoted basis points / 10,000 from two
reviewed operands. It does not require fabricating a source-backed mathematical
constant. Seven new regressions and **55 independent forward/adversarial cases**
pass. The [independent proof](p6/results/conversion-independent.json) and
[version record](p6/results/post-model-correction.json) identify this post-model
change. **No writer was prompted with these final patch versions.**

A separate replay changed only the two independently justified conversion
decisions; all 277 other decisions, candidate/source bytes, plans, recipient
drafts and first-pass scores stayed unchanged. Six numeric fields then qualified,
bringing the result to **233 reviewed and 46 blocked**. Both composed handoffs
still emit no reviewed recipient draft. The remaining blocks are local label,
metadata-location and compound-prose representations, not newly identified false
financial values. The original frozen audit remains unchanged.

The whole-folder replay also found an access receipt added after the writer's
earlier workflow attempt but omitted from its file map. The actual final directory
therefore fails inventory reconstruction. Naming that receipt as an alternate
control passes inventory but still fails combined review; this diagnostic does
not repair the file map or establish clearance. The original writer files were
not changed to obtain a pass.

Both audits and their exact-person access records are in the archive under
`control-audit/P6-02--with-skill/`; the separate correction is in its
`conversion-followup/`. Final code is retained under `post-model-code/`.
The portable replay there reproduces both 279-field results and all four blocked
combined receipts after archive extraction. Source and draft judgments are still
recorded model-reviewer assessments; there was no qualified professional approval.

## Software verification and preservation

The complete wealth package sweep passes all 173 executable entries, all 27 wealth
structure checks and synchronization of 88 portable helper/reference copies across
eleven skills. All 90 new P6 repository tests pass. Focused Python correctness lint
and the contributor policy check pass; repository hooks are enabled.

An earlier 448-method wealth suite passed. The final-code 453-method run then had
two global catalog-inventory failures caused by a concurrently added
`cross-border-financial-crime-case-reviewer` outside this phase; all other methods
passed. Once that concurrent catalog update arrived, both failed checks passed on
targeted rerun without modifying unrelated work. Thus all 453 methods have passing
final-code evidence, with the intermediate failures retained. This is not a claim
that every unrelated domain suite was rerun. The
[software logs](p6/results/software-checks/final-checks.json) retain exact commands
and outcomes. After the separately recorded basis-point conversion correction,
the complete **460-method wealth suite passed in one run**, along with renewed
structure, synchronization and focused lint checks. Native calculation code was
unchanged by that final conversion correction.

The host skill-authoring validator rejects all eleven packages because its
frontmatter allowlist omits the repository's existing `compatibility` field.
[METADATA-SCHEMA.md](../METADATA-SCHEMA.md) and the repository validator explicitly
support that field. It was preserved; the host-validator failures are retained in
[skill-authoring-validation.json](p6/results/software-checks/skill-authoring-validation.json)
and are not reported as passing authoring checks.

All ninety preexisting wealth documentation/evidence files retain their original
hashes, including P4/P5 archives, cases, rubrics, scores and correction history.
See [preservation.json](p6/results/preservation.json). Unrelated concurrent edits
are not attributed to this phase.

## Acceptance boundary

Recorded review and permission declarations remain unauthenticated. Hashes prove
content binding, not truth; exact spans do not prove semantic entailment. The
checker covers the declared dedicated work folder, not arbitrary files elsewhere,
and a snapshot check cannot prevent modifications after verification. Deployment
must enforce storage access, reviewer identity and delivery controls.

Local metadata can label local work, not establish client facts. Native balance
inventories cannot identify the same economic asset repeated under different local
IDs without source review. Preserved original issue fields are only as faithful
as the detached comparison to source. Separate source and draft judgments remain
necessary. No human professional approval, live-client test, full-catalog routing
benchmark, client delivery, account action or production release occurred.

The next acceptance work is to make native/local metadata and compound prose
claims reviewable without relabeling them as supplied facts, reduce unnecessarily
large field inventories, and complete a correctly inventoried end-to-end handoff
with genuine separate review. Extend fresh task coverage to the five other
updated packages before claiming general reliability. Authenticated identities,
source permissions, storage enforcement and qualified professional acceptance
remain deployment prerequisites; Q1 specialist depth remains separately prioritized.
