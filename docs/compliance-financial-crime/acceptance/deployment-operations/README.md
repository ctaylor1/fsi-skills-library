# A3 deployment and operational controls

A3 prepares the evidence for institutional review of a specific release in a specific environment. The portfolio covers 46 packages and 138 package and gate cells. The local rehearsal records software observations. Actual enterprise access, controls, ownership and recovery evidence remain institution-owned. Formal A3 acceptance stays open. [Review requirements](requirements.json)

Prepare a packet from the repository root. Choose a fresh output directory.

```sh
python3 -B tools/compliance_deployment_acceptance.py prepare \
  --as-of 2026-11-07 --output /tmp/cfc-a3-preparation
```

The packet includes the package and control snapshot, the local rehearsal and its artifacts, and `scope-template.json` and `records-template.json` templates. Review the scope and issue counts in `assessment.json`. Replay uses the Python implementation and version recorded in the rehearsal report. Prepare a fresh packet after a runtime, package or control change.

Use a separate packet for each distinct target scope. Complete the eight institutional fields and the four deployment fields. `environment_id` identifies the actual environment. `release_id` identifies the immutable release candidate. `configuration_sha256` binds the governed candidate configuration. `service_principal_id` identifies the service principal or a governed identity profile that lists the principals and permissions in scope. Use exact identifiers and retain unknown fields as null.

The review packet has four fields. Use `compliance-deployment-operations-records/1.0` in `schema_version` and preserve the prepared `snapshot_sha256`. Keep `configuration` null until an approved review copy is available. Set it to an object with a relative `path` below the evidence root, its `sha256` and a `locator`. The file bytes, recorded digest and scope's `configuration_sha256` must agree. Have the environment owner document how the reviewed configuration corresponds to the actual candidate configuration, including any redaction. Supply one record in `records` for each package and each of `tools`, `safety-compliance` and `operations` using the shared fields below.

| Record fields | Required binding |
| --- | --- |
| `record_id`, `package`, `gate`, `content_sha256` | Unique record ID, exact package name and digest from the snapshot, and one A3 gate |
| `scope` | The complete twelve-field scope for the assessed candidate |
| `reviewer` | Supplied `name`, `role` and `authority_basis` for the named control owner |
| `reviewed_on`, `effective_from`, `expires_on` | Review date and effective interval as `YYYY-MM-DD` |
| `decision`, `rationale`, `unresolved_issues` | `accepted`, `rejected`, `needs-work` or `not-applicable`, a supported rationale, and an array of unresolved issues |
| `evidence_kind`, `evidence` | Use `institutional` for actual institutional evidence. Provide an array of objects with a local relative `path`, its `sha256` and a `locator` for the observed control and affected packages |

Preserve adverse, expired and competing records and supply reconciliation evidence where needed. For `not-applicable`, provide the accountable owner's determination, the precise exclusion and its scope evidence. Use approved review copies of restricted materials, retaining the source reference and redaction history. Keep original credentials and restricted captures in the institution's controlled stores.

Assess working copies of the templates and the rehearsal report using the same rehearsal directory.

```sh
python3 -B tools/compliance_deployment_acceptance.py assess \
  --as-of 2026-11-07 \
  --snapshot /tmp/cfc-a3-preparation/snapshot.json \
  --scope /path/to/scope.json \
  --records /path/to/records.json \
  --evidence-root /path/to/approved-review-copies \
  --rehearsal /tmp/cfc-a3-preparation/rehearsal/rehearsal-result.json \
  --rehearsal-root /tmp/cfc-a3-preparation/rehearsal \
  --output /tmp/cfc-a3-assessment
```

Local checks bind bytes, scope, dates and supplied decisions. A positive record can reach `supplied-unverified`. Missing or changed configuration keeps positive records unresolved and preserves the supplied observations. Review owners establish the validity and sufficiency of institutional evidence and decide disposition through their authorized process. Collect target-environment observations and hand them to release owners using the operating sequence. [Operating evidence runbook](RUNBOOK.md)
