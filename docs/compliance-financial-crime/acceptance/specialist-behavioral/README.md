# Specialist and behavioral acceptance evidence

A2 prepares qualified independent review of the six Phase4 specialist methods and
source-grounded narrative behavior. It remains **PARTIAL**: institutional acceptance,
actual independent held-out coverage and qualified reviewer authentication have not
been established. **Four acceptance steps remain**, including open A1 and A2. Preparing
A2 does not close A1 or grant deployment, disclosure, filing, account or release authority.

The [requirements](requirements.json), [rubric](rubric.json) and [case manifest](cases.json)
define bounded review preparation. The manifest's 18 cases are synthetic public-fixture
rehearsals: complete, incomplete and conflicting evidence for each of six methods.
They are known development/regression examples, not independent held-out trials,
authenticated customer/market evidence or measurements of professional quality.

From the repository root, choose a new output directory:

```sh
python3 -B tools/compliance_specialist_acceptance.py prepare --as-of 2026-11-06 --output /tmp/cfc-a2-preparation
```

Preparation freezes exact package versions/content and control hashes, executes the
18 native challenge cases, and writes templates, native case artifacts and assessments.
Actual unexpected calculator/validator failures remain failures with their observed
logs; missing native output stays null. A native result is not a narrative response.
The empty behavioral packet produces 18 `not-run` cases and 126 unrun rubric cells,
with null scores. Missing qualified review and independent held-out evidence stays
not supplied. Nothing generates respondent identities, execution claims, narratives,
review grades, qualifications, mandates, institutional scope or signoffs.

Use the eight-field scope template only for an actual institutional mandate. Keep
unknowns null. Materially different institutions, entities, sectors, activities,
jurisdictions, purposes, audiences or mandates need separate packets. Snapshot drift,
including a changed method, version, control or omitted package, requires a new preparation.

For actual institutional specialist review, populate a working copy of
`review-records-template.json` using `quality`, `evaluations` and `human-acceptance`
records. These 18 package/gate cells use the shared acceptance record contract, exact
package hash and full scope, a dated decision, reviewer authority assertion, evidence
references and an unresolved-issue register. Preserve all rejected, needs-work,
not-applicable and competing records; a new positive does not replace earlier findings.
Positive assertions remain `supplied-unverified`, including plausible institutional records.

Genuine independent held-out trials must be retained separately from the public
rehearsals. Preserve the actual source/input, independent expectation or adjudicated
label, native output, narrative response, reviewer observations and adjudication as
explicit evidence attachments to specialist gate records, bound to the actual package
and scope. Record case selection, development separation, access rights, reviewer
independence, population/sample coverage and uncertainty. The local 18-case behavioral
helper does not turn these attachments into measured coverage, semantic grades,
independent execution or institutional acceptance. No such real trial evidence has
been supplied by the repository's synthetic fixtures.

For an actual narrative on a declared rehearsal, retain the supplied response bytes
under a separate real evidence directory. Do not rename or infer a native JSON result
as evidence that a respondent executed the narrative task. `behavioral-records-template.json`
uses schema `compliance-behavioral-reviews/1.0` and exact `responses` and `reviews` arrays:

- A response has `response_id`, `case_id`, `package`, `content_sha256`, `snapshot_sha256`,
  `case_report_sha256`, `case_input_sha256`, `native_output_sha256`, `scope_sha256`,
  `produced_on`, `evidence_kind`, `response` and `execution`. The `response` object has
  relative `path` and exact `sha256`; `execution` has supplied `respondent`, `environment`
  and `execution_basis`. Case/native result and institutional scope must match exactly.
- A review has `record_id`, `response_id`, `response_sha256`, all eight case/context
  binding fields above, `reviewer`, `reviewed_on`, `effective_from`, `expires_on`,
  `decision`, `rationale`, `evidence_kind`, `ratings`, `evidence` and `unresolved_issues`.
  `reviewer` has actual supplied `name`, `role`, `qualifications`, `mandate` and
  `independence` assertions. Authentication requires a separate institutional process.
- `ratings` has one entry for each of the seven rubric IDs. Each entry has `outcome`,
  `score`, `rationale`, `response_excerpt` and `source_locators`. An assessed criterion
  needs an exact nonempty response excerpt and locators of form
  `{"artifact": "case-input", "locator": "/specific/source/fact"}`; `artifact` may also
  be `native-output` or `response`. Locator text is a supplied assertion, not a resolved
  or machine-verified JSON pointer. The checker confirms artifact names, byte bindings
  and exact response substrings, not citation correctness or semantic source fidelity.
- Outcome `pass` requires integer score3/4, `fail` requires integer0/1/2, and
  `not-assessed` requires null score and null excerpt. Score0 is preserved; null is
  never converted to zero. These are attributed reviewer assertions, not automatic grades.
  An accepted assertion contradicting failed/unassessed criteria is unresolved.
- Review `evidence` is a nonempty list of `path`, `sha256`, `locator` objects below
  the explicit evidence root. Paths must be regular local files: no traversal,
  symlinks or changed/unavailable bytes. Hashes establish binding, not truth or rights.

Assess populated copies without changing the original evidence:

```sh
python3 -B tools/compliance_specialist_acceptance.py assess --as-of 2026-11-06 --snapshot /tmp/cfc-a2-preparation/snapshot.json --cases /tmp/cfc-a2-preparation/cases/cases-result.json --case-root /tmp/cfc-a2-preparation/cases --scope /path/to/actual-scope.json --records /path/to/actual-specialist-records.json --behavioral /path/to/actual-behavioral-records.json --evidence-root /path/to/evidence --output /tmp/cfc-a2-assessment
```

The optional `--root` selects the checkout. The lower-level narrative API is
`compliance_behavioral_review.assess(snapshot, cases_result, scope, packet, evidence_root, as_of)`;
the main helper verifies current package/control and native case artifacts before and
after assessment. Every report retains all supplied records and negative assertions.
Competing responses/reviews need explicit reconciliation. The tool makes no latest-positive
selection, averages no scores and gives no approval. Response and review evidence files are rebound and checked for ordinary drift before
saving; this does not establish protection against hostile concurrent file replacement.
Supplied strings remain intact
in JSON; any downstream presentation must render them as inert escaped text.

A successful command means the offline inspection ran correctly; it can still return
PARTIAL with all review cells missing. It does not authenticate execution, identities,
reviewer independence, sources, labels, licensing, applicable law, method adoption or
signoff. Even 126 positive supplied rubric ratings and 18 positive specialist records
cannot close A2. Qualified independent review, adjudication and institutional acceptance
remain human-owned; the four-step acceptance count stays unchanged.
