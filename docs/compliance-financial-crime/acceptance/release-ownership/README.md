# A4 release and continuing ownership

A4 prepares the release decision and continuing ownership evidence for the 46-package candidate portfolio. With A4 prepared, all four acceptance workflows are implemented. Four formal acceptance steps remain open. The institutional release authority and named continuing owners make and record their decisions through the institution’s authorized process. [A4 review requirements](requirements.json)

Prepare a packet from the repository root in a fresh output directory.

```sh
python3 -B tools/compliance_release_acceptance.py prepare \
  --as-of 2026-11-08 --output /tmp/cfc-a4-preparation
```

The packet contains `snapshot.json`, `candidate-inventory.json`, the scope and record templates, and the JSON and Markdown assessments. The inventory identifies the exact package versions and content digests and references the retained A1, A2 and A3 evidence. Collect the institution’s actual dispositions and ownership acknowledgments using the release runbook. Prepare a new snapshot when the package or control bytes change. [Release and ownership runbook](RUNBOOK.md)

Use a working copy of `scope-template.json` for each distinct target. Complete the institution, legal entity, sector, activity, jurisdiction, purpose, audience and mandate fields. Pin the `environment_id`, `release_id`, `configuration_sha256` and `service_principal_id` for the actual release candidate. A governed identity profile may identify the principals and permissions in scope. Retain unknown fields as null. [Deployment scope and evidence guide](../deployment-operations/README.md)

Use `records-template.json` with schema `compliance-release-ownership-records/1.0` and preserve the `snapshot_sha256`. Keep `configuration` null until an authorized review copy is available. Provide its relative `path`, `sha256` and `locator` under the evidence root. Match the file bytes and digest to `configuration_sha256` in scope. Attach approved review copies of supporting evidence and preserve source references and redaction lineage. The institution retains credentials and restricted originals in its controlled stores.

## Dispositions and ownership records

Supply disposition records in `dispositions` for A1, A2, A3 and A4. The A1 and A2 evidence traces the institutional decision and the exact package and method coverage to the candidate. The A3 evidence also establishes coverage of the exact environment, configuration and execution identity. The A4 disposition cites the evidence reviewed, any restrictions or exceptions, the decision authority and the applicable release scope and interval.

| Disposition fields | Required binding |
| --- | --- |
| `record_id`, `step`, `snapshot_sha256`, `scope` | Unique record ID, required step, exact snapshot digest and full twelve-field scope for the candidate |
| `reviewer` | Named decision maker with supplied `name`, `role` and `authority_basis` |
| `reviewed_on`, `effective_from`, `expires_on` | Decision review date and effective interval in `YYYY-MM-DD` |
| `decision`, `rationale`, `unresolved_issues` | `accepted`, `rejected`, `needs-work` or `not-applicable`, the supported reason and the unresolved issue list |
| `evidence_kind`, `evidence` | Use `institutional` for actual institutional evidence and supply a list of `path`, `sha256` and `locator` references below the evidence root |

Supply continuing assignments in `ownership` for the 46 packages. Use the disposition record fields above with `package`, `content_sha256` and `gate` in place of `step` and the record-level `snapshot_sha256`. Set `gate` to `operations`, use the package content digest from the snapshot, and identify the accountable owner in `reviewer`. Attach that owner’s acknowledgment and authority evidence. Supply `responsibilities` with nonempty text for `source_updates`, `change_control`, `incident_response` and `recertification`. Set `next_recertification_on` after `reviewed_on` and within the assignment’s effective interval. A date before the assessment date is overdue. A review due on the assessment date remains current. [Record requirements](requirements.json)

Preserve adverse, overdue and competing records. A `not-applicable` assertion leaves a required disposition or assignment unresolved. A favorable A4 assertion depends on favorable prerequisite and owner evidence whose review and effective dates support the release decision date.

Assess working copies using the prepared snapshot and an explicit directory for review evidence.

```sh
python3 -B tools/compliance_release_acceptance.py assess \
  --as-of 2026-11-08 \
  --snapshot /tmp/cfc-a4-preparation/snapshot.json \
  --scope /path/to/scope.json \
  --records /path/to/records.json \
  --evidence-root /path/to/approved-review-copies \
  --output /tmp/cfc-a4-assessment
```

Local checks compare candidate bindings, the supplied configuration and evidence bytes, scope, dates, coverage and recorded decisions. A favorable supplied record can reach `supplied-unverified`. Release authority, approval, ownership sufficiency and any deployment or continuing operating action stay with the institution.
