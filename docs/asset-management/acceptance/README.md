# Asset management acceptance evidence preparation

Prepare a local review dossier for the existing AM methods, with evidence bound to
specific package bytes and institutional scope. These tools collect and check
supplied evidence; they do not authenticate reviewers, approve an investment method,
provide source access or authorize deployment.

The nine fixed gates come from the [repository build standards](../../BUILD-STANDARDS.md#release-gates-acceptance-criteria).
[requirements.json](requirements.json) describes the AM records and accountable roles
needed for those gates. It cannot replace the institution's actual approval process.

## Prepare a software checkpoint

Run from the repository root with the normal Python environment. Choose new output
names for each observation; the tools refuse existing evidence destinations.

```sh
python3 tools/run_asset_management_portable.py --output /tmp/am-portable-review.json
python3 tools/check_asset_management_readiness.py --as-of 2026-11-05 \
  --portable-report /tmp/am-portable-review.json \
  --output-directory /tmp/am-review-dossier
```

Use the actual assessment date for a new review. The example uses November 5, 2026.
The portable output's parent directory must already exist. Dossier files are read
back after saving; an exit code of zero means the dossier was produced, not that an
institutional gate passed.

The **AM acceptance inventory contains 64 packages**. Its default dossier covers
those packages only. The **affected portability inventory contains 93 packages**:
it also includes migrated Research, Banking and shared owners whose original AM
migration interfaces remain relevant. Passing their local commands does not
transfer their professional ownership to AM or approve all 93 packages for one
institutional use. Use the snapshot's selected names and exact paths to distinguish
the two scopes; do not treat a historical package count as an approval boundary.

The snapshot binds package content, evaluation manifests and expected command
contracts, relevant selected catalog rows, governance references and readiness
tooling. A changed method, dependency or selected package invalidates prior matching
software evidence. Unrelated catalog additions do not by themselves change the
selected package evidence.

The portable runner copies packages to separate temporary installations, uses the
current Python interpreter without a shell, strips Python import-path overrides,
records declared expected failures, and checks source and installation content for
drift. Unsupported command syntax, timeouts, absent coverage, unexpected output,
changed files or conflicting observations prevent a passing software report.
These are trusted local repository programs: a temporary installation is not a
security sandbox or evidence of live connector isolation.

Natural-language and planned evaluations remain explicitly **not run** when no
executable command is provided. They are not counted as successful behavioral,
practitioner, source-access or deployment tests. A matching supplied software report
is internally consistent evidence, not an authenticated attestation.

Use the separate [source-grounded behavioral protocol](behavioral-evaluation.md) to
freeze raw task records, retain first responses and collect criterion-level reviews.
Its synthetic six-case pilot is a separate diagnostic inventory; it does not mark
the portable runner's declared nonexecuted cases complete or supply institutional
acceptance receipts.

The broader [declared-scenario protocol](declared-evaluation.md) binds original
manifest IDs to fresh responses and separate criterion reviews. Its supplemental
native variants retain explicit fixture mutations and observed results. Read the
[local campaign record](../acceptance-completion-2026-11-05/README.md) for actual
coverage and failures; the portable runner's `not-run` field still means that it
does not execute natural-language declarations itself.

Use the [empirical protocol](empirical-protocol.md) for source-bound comparison,
timing, costs, correction burden and actual accessibility sessions, and the
[external acceptance runbook](external-acceptance.md) for source, gateway, engine
and operational evidence. Their current packets deliberately retain unavailable
institutional inputs and unperformed observations. Neither checker grants approval.

## Define one actual review scope

Begin with [scope-template.json](scope-template.json). Its fields are deliberately
null. An inventory can be prepared with unknown scope; a complete institutional
receipt cannot. Do not invent an institution, mandate, method, engine or audience
to fill a template.

One review scope identifies one actual method/version and subject/book/mandate
context. Select only the packages genuinely reviewed in that context:

```sh
python3 tools/check_asset_management_readiness.py --as-of 2026-11-05 \
  --package portfolio-performance-attributor \
  --scope /path/to/review/scope.json \
  --records /path/to/review/records.json \
  --portable-report /tmp/am-portable-review.json \
  --output-directory /tmp/attribution-review-dossier
```

| Scope field | Required meaning when supplied |
|---|---|
| `institution` | Actual accountable institution or legal entity. |
| `environment` | Named intended environment, such as a specific controlled pilot; not an inferred production authorization. |
| `capacity` | The participant's professional capacity, such as investment manager, asset owner or fund operator, supported by the review evidence. |
| `subject_type` | The actual portfolio, fund, share class, mandate, account, institution or other supported native subject type. |
| `object_id` | Stable identity of that native subject, bound to its source records. |
| `mandate_id` | Exact mandate or a supported, explicitly reviewed non-mandate scope. |
| `book_basis` | Applicable accounting/position/valuation basis and its named version or reviewed definition. |
| `currency` | Actual currency or explicitly reviewed nonmonetary scope; never an implicit conversion. |
| `jurisdiction` | Reviewed applicable jurisdiction/profile context; a country label alone does not establish applicability. |
| `method` | Exact native method, mode or extension under review. |
| `method_version` | Pinned method version; not a moving label such as latest. |
| `engine_profile` | Versioned engine and acceptance scope, or an explicitly evidenced local-calculation boundary. |
| `source_profile` | Versioned source lineage, permitted purpose/audience, point-in-time and access profile. |
| `audience` | Exact permitted review audience; internal evidence does not authorize external publication. |

Every field is either a known string or null. A complete receipt must repeat all
fields exactly and leave none unknown. Labels such as `local-no-engine` or
`no-mandate-under-reviewed-scope` are meaningful only when the supplied evidence
supports that boundary; the checker never generates them. Do not reuse a blanket
scope across materially different funds, books, jurisdictions, methods or audiences.
Create separate dossiers when those dimensions differ.

Scope equality checks supplied assertions; it does not prove that the declared
method is appropriate, that the book is complete, or that a reviewer has authority.
Use the receiving package's actual contract and the
[AM contract guide](../CONTRACTS-AND-PACKAGING.md) to establish those mappings.

## Collect source-linked review records

Use [review-records-template.json](review-records-template.json), which contains no
reviews, and [receipt-schema.json](receipt-schema.json). For each record provide:

- A unique `record_id`, canonical selected package and one of the nine fixed gate IDs.
- That package's current `content_sha256` from `snapshot.json`.
- The complete exact review scope described above.
- Reviewer name, role and source-backed `authority_basis`; these remain supplied assertions.
- Actual `reviewed_on`, `effective_from` and `expires_on` calendar dates. A review must
  exist by the assessment date and be effective on it.
- `accepted`, `rejected`, `needs-work` or `not-applicable`, with a concrete rationale.
  A not-applicable assertion still needs an accountable reviewer and supporting evidence.
- An `evidence_kind` of `institutional`, `synthetic` or `unknown`, and local evidence
  references with exact relative path, SHA-256 and source locator.
- An explicit `unresolved_issues` list. An empty array is a supplied assertion;
  visible open issues remain unresolved.

Keep evidence files beneath the records file's directory. Absolute paths, parent
traversal, symlinks, missing or nonregular files and changed content do not qualify.
Each referenced file is hashed locally; its body is not copied into the dossier.
The dossier does retain supplied records, reviewer assertions, locators and scope,
so store it under the institution's applicable access and retention controls.
No evidence file is executed or fetched from a network by the dossier checker.

Multiple records for the same package and gate require owner reconciliation.
The checker does not discard a negative record or automatically choose a later
positive one. Preserve earlier dossiers and original receipts when preparing a
reconciled review packet.

## AM evidence expectations

Read the [source and method governance](../SOURCE-GOVERNANCE.md) before collecting
records. Evidence must preserve economic date, known-at date, source/version,
units, currency, book basis, ownership, actual permitted use and explicit unknowns.
A golden output regenerated by a calculator is a regression fixture, not an
independent numerical benchmark. Matching hashes do not establish source truth.

For transparent local methods, preserve the method specification, independent
calculations, tolerances, supported domain, residuals and unsupported cases. For
complex pricing, risk, optimization or production accounting, identify the approved
institutional engine and its actual acceptance scope rather than substituting a
simplified local model. The [specialist engine contract](../../../shared/asset-management/specialist-engine-contract.md)
binds supplied requests, model/method versions, complete metric inventories, units
and separate benchmark evidence; it does not invoke or certify an engine.

Actual data-access acceptance is separate from offline receipts. The
[gateway contract](../../../shared/asset-management/gateway-contract.md) requires
institution-provisioned identity, licenses and permission policy and fresh permission
checks for new reads. A saved allowed flag is not a current entitlement. Real denied
access, license expiry/revocation, stale data, provider failure and recovery evidence
must come from the intended deployment and its accountable owners.

Professional reviews must distinguish analytical drafts from authorization to trade,
rebalance, strike NAV, book accounting entries, transfer tokens, vote proxies,
publish regulated material or submit filings. No gate record grants those actions.
Investment Research remains responsible for neutral security research; adjacent
legal, tax, compliance, financial-crime and technology owners retain their own jobs.

## Interpret the dossier

The dossier contains `snapshot.json`, `readiness.json` and a human-readable
`report.md`. Read the actual states, supplied records and issues rather than
inferring acceptance from a successful command or package count.

| Gate state | Meaning |
|---|---|
| `not-supplied` | No record was supplied for this fixed gate. |
| `invalid-or-unresolved` | Missing scope, bad dates, identity/hash mismatch, changed/unavailable evidence, open issues, synthetic/unknown evidence or multiple records require resolution. |
| `recorded-negative` | A current, internally consistent supplied record says rejected or needs-work. |
| `supplied-unverified` | A complete, current, scope-matched accepted/not-applicable assertion labeled institutional was supplied. Source truth, reviewer identity and authority have not been authenticated. |

Even nine `supplied-unverified` records do not establish acceptance. The dossier
retains institutional acceptance as `not-established`, deployment authority as
false and no action taken. The existing professional, control, model, access and
operating owners must separately authenticate and accept the evidence.

External source-workbook reconciliation also remains separate: rebuilding catalog
JSON/CSV from current rows does not read or reconcile the external workbook.
The tools add no live source credentials, engine approvals, professional signoffs,
new skill packages or production deployment.
