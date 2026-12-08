# Source and legal-method acceptance evidence

A1 is **PARTIAL** pending actual institutional scope, authenticated source and licensing/label evidence, adopted legal/method packs and qualified reviewer mandate/signoff. All **4 acceptance steps remain**. Preparing this packet or supplying plausible positive records does not close A1. The tool always reports institutional acceptance as `not-established` and gives no deployment or action authority.

The [requirements](requirements.json) define source and professional review criteria. The real [scope template](scope-template.json) contains eight explicit nulls; the [record template](records-template.json) is empty. Neither contains invented institutions, reviewer identities, mandates, signoffs or adoption decisions. Use separate scopes and packets for materially different institutions, entities, sectors, activities, jurisdictions, purposes, audiences or mandates.

Prepare evidence with the standard library helper from the repository root:

```sh
python3 -B tools/compliance_source_acceptance.py prepare --as-of 2026-11-06 --output /tmp/cfc-a1-preparation
```

Choose a new explicit output directory. Preparation writes `snapshot.json`, `scope-template.json`, `records-template.json`, `assessment.json` and `assessment.md`, then reads saved artifacts back. Output directories must not already exist or fall inside package/control directories. This workflow does not change the source workbook, historical Phase 1–4 verification records, source catalog, closeout tracker or release status.

The snapshot binds the exact 45 installed master capability records (43 CFC plus privacy and market surveillance), the retained communications owner from the Phase 2 promotion split, every package file and explicit package version. It also binds current shared CFC resources, manifests, catalog additions/overrides, source references, the checker, shared acceptance mechanics and this contract. It deliberately requires 46 distinct installed packages; changing the supported portfolio requires an explicit contract update. Assessment validates the snapshot against current package and control contents before and after inspecting evidence. A changed package, version, control, omission, rename or self-rehashed snapshot requires a new preparation checkpoint.

Populate a working copy of the scope only from actual institutional instructions. Keep unknowns null. Retain the snapshot. Collect evidence under a separate real directory, preserve source and method versions and keep all negative or competing reviews. An institutional record has exactly these fields:

- `record_id`, `package`, `gate`, `content_sha256` and `scope`: a unique identifier, selected package, `sources` or `human-acceptance`, exact package hash from the snapshot, and all eight exact scope fields.
- `reviewer`: an object containing `name`, `role`, `authority_basis`; all are actual supplied assertions awaiting independent authentication.
- `reviewed_on`, `effective_from`, `expires_on`: explicit `YYYY-MM-DD` dates. Future, expired, malformed or inconsistent reviews remain unresolved.
- `decision`: `accepted`, `rejected`, `needs-work` or `not-applicable`; `rationale` must explain the exact review and any justified non-applicability. A claimed decision remains unverified.
- `evidence_kind`: `institutional` for actual institutional review records. Synthetic, technical and replay records are retained with a non-institutional evidence issue.
- `evidence`: a nonempty list of exact `path`, `sha256`, `locator` objects. Paths are relative POSIX regular files below the evidence root; traversal, symlinks, unavailable or changed files fail validation. Hashes prove byte binding, not source truth or permission.
- `unresolved_issues`: an explicit list. Any unresolved issue prevents a clean supplied record. Empty lists and known zero values in the retained packet/evidence are preserved.

Keep technical public-source verification and actual workbook reconciliation as separately bound evidence attachments with their limitations. They do not replace source-owner licensing records, legal applicability/adoption or reviewer authority. The machine checks scope, content, file and date consistency; it does not interpret legal sufficiency or authenticate people. Source/method provisions in `requirements.json` require actual owner review, not boolean assertions.

Assess a supplied packet without changing it:

```sh
python3 -B tools/compliance_source_acceptance.py assess --as-of 2026-11-06 --snapshot /tmp/cfc-a1-preparation/snapshot.json --scope /path/to/actual-scope.json --records /path/to/actual-records.json --evidence-root /path/to/evidence --output /tmp/cfc-a1-assessment
```

The optional `--root` selects a checkout. The Python APIs are `prepare(root, output, as_of)` and `assess(root, snapshot, scope, packet, evidence_root, as_of)`. `assess` returns a result; the CLI saves JSON and concise Markdown into the new output directory. Invalid input/snapshot integrity returns exit 1. A correctly executed assessment returns exit 0 even while A1 remains `PARTIAL`; exit 0 describes tool execution, not acceptance.

All supplied records and their hashes remain in the result. Negative decisions are recorded; multiple records for one package/gate require reconciliation and never select a latest positive winner. Missing gate cells, missing scope, future/expired reviews, wrong scope, unsupported fields, altered evidence, technical/synthetic evidence and disputed reviews remain explicit. Even 92 current positive institutional assertions yield only `supplied-unverified` review cells. Source/identity authentication and legal-method adoption stay false; the acceptance tracker is never advanced. Institutional completion and the resulting count of 3 remaining steps require a separately authorized, authenticated human acceptance process.
