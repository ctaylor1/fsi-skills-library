# External Asset Management acceptance workstream

The local preparation is complete. Actual institutional acceptance remains not established: no institution, approved gateway, engine access, source records, practitioner reviewers or target deployment environment have been supplied. The [current evidence packet](../acceptance-completion-2026-11-05/verified-external/report/report.md) records all 16 operational cases as **not run**, all 14 scope fields as `null`, and nine missing provisioning responsibilities. Its 64 package identities describe the local software population; they do not imply deployment at an institution. The earlier `external-acceptance-current/` packet remains a historical checkpoint.

The offline checker prepares a fixed checkpoint, validates supplied evidence references and replays captured exchanges through the existing gateway and engine contracts. It makes no service calls and cannot authenticate a provider, identity, license, benchmark independence or institutional decision. The [machine evidence contract](external-acceptance-contract.md) describes its inputs and limits. Existing nine-gate professional acceptance remains separate: use the repository readiness/receipt workflow after actual authorized reviewers make their decisions.

## Provision before collecting operational evidence

| Owner | Required action and retained evidence |
| --- | --- |
| Product / deployment owner | Select applicable packages; fix institution, environment, capacity, subject, portfolio/book, mandate, basis, currency, jurisdiction, method/version, engine/source profiles and audience. Identify the controlled target environment and authorized test boundary. |
| Identity / access owner | Supply independently administered gateway policy, fixed HTTPS origin, principal, dataset/purpose/audience allowlist and policy approval reference. Provision the credential through the institution's secret mechanism; never put its value in an evidence packet. |
| Data / license owner | Confirm real source licenses, effective/expiry dates, permitted purpose and audience, entitlement, retention and redistribution limits. Supply scoped records and source-to-field mappings. |
| Engine service / model owners | Provide the approved engine, product/method/model versions, supported and unsupported methods, permitted operation, acceptance record, limitations and access. The offline harness does not implement production pricing, optimization or accounting. |
| Independent benchmark owner | Supply separately derived results, input coverage, units, tolerances, method/version and independence evidence fixed before comparisons. |
| Qualified practitioners / control owners | Supply reviewer identity, role, authority, qualifications and scope. Review actual sources, methods, usability and unresolved issues; record real decisions in the separate nine-gate receipts. |
| Operations owner | Establish target-specific service objectives, alerts, incident owner, recovery/rollback conditions and controlled test authorization. Retain failed attempts, recovery events and versions. |

Unresolved facts stay `null`. A null-scoped plan is useful as an inventory and missing-input report; it cannot be used to establish scope acceptance. Once scope is known, prepare a new checkpoint rather than editing old evidence. Select a narrower package population with repeated `--package` options when appropriate. Do not infer a production target from the all-package local preparation.

## Run the controlled operational cases

Only an authorized institution operator performs these steps in its controlled environment. Preserve original audit records in the institution's approved storage. Retain source-safe, nonsecret evidence copies and explicit references; do not transform synthetic records into live captures. Use fresh request IDs/nonces for actual reads. Fixed historical receipts never authorize another read.

| Case | Controlled action and expected observation |
| --- | --- |
| `gateway-approved-read` | Perform the approved fixed GET permission request followed by fixed GET snapshot request. Retain exact request fields, policy, principal, nonce, request/content hashes, UTC receipt/check clocks and response content. Only a fresh, allowed, exactly bound snapshot is delivered. |
| `gateway-denied-read` | Use an institution-approved denied entitlement test. The permission receipt is bound to the request but `allowed` is false; no snapshot request or result follows. |
| `gateway-stale-permission` | Inject an old receipt in the controlled gateway test, still before its expiry but older than policy maximum age. The client rejects it before the snapshot read. |
| `gateway-expired-permission` | Supply an otherwise bound receipt whose expiry precedes the check clock. The client rejects it. Separately review license contract expiry; receipt expiry alone does not interpret the license. |
| `gateway-binding-tamper` | Alter a request, principal or nonce binding in a controlled response. The client rejects it before obtaining a snapshot. Preserve the original and challenged bindings. |
| `gateway-content-tamper` | Alter snapshot content without updating its supplied content hash. The client withholds the result. This tests content consistency, not truth of a provider's original records. |
| `gateway-revoked-read` | The access owner records a real scoped revocation after the initial permission check and before snapshot fulfillment. Capture the bound revocation event and the snapshot denial. No dependent result is delivered. This requires provider/identity audit corroboration; a replay cannot prove that revocation happened. |
| `gateway-transient-recovery` | Introduce an authorized transient failure and then recovery within the bounded retry policy. Request identity/cutoff stay fixed, and permission remains fresh before and after snapshot delivery. Retain every failed and successful exchange. Exhausted retries must withhold results. |
| `engine-complete-challenge` | Run the approved pinned method with full detached inputs; retain the exact request hash, engine results and independent benchmark. All expected metrics, units and tolerances reconcile. A contract comparison is not engine approval. |
| `engine-request-tamper` | Challenge a captured request without updating the result/benchmark binding. The contract rejects it without substituting values. |
| `engine-unit-tamper` | Challenge a supplied unit against the expected metric inventory. Reject without implicit conversion. |
| `engine-unsupported-method` | Obtain the approved engine's actual unsupported-method response. Withhold dependent values and record no fallback calculation. The generic contract only tests the captured unsupported status. |
| `engine-benchmark-breach` | Challenge an actually out-of-tolerance result; preserve benchmark origin and tolerance approval. Withhold dependent values and retain the discrepancy. |
| `source-fidelity-and-license` | Qualified owners review field mapping, completeness, economic/known dates, permitted use, license expiry and source conflicts. Record each criterion and evidence separately. |
| `operational-recovery-and-rollback` | Observe target monitoring/alerts, bounded failure, authorized recovery, rollback, preserved failed attempts and exact version bindings. Actual rollback action and authority are established outside this offline tool. |
| `professional-scope-review` | Actual qualified reviewers assess authority, scope/method, source truth, limitations, usable output and nine-gate review receipts. Record each conclusion and unresolved issue. |

For a deployment change, collect a new plan/checkpoint and reassess affected cases. Never overwrite a failed observation with a later pass: retain both, investigate the conflict, and link the resolution in the institution's review process. The checker conservatively reports multiple observations for one case as conflicting.

## Prepare and inspect supplied evidence

Commands below are run from the repository root. Use a new output directory for every checkpoint. Store institutional records outside the public repository unless their classification explicitly permits inclusion.

```sh
python3 -B tools/asset_management_external_acceptance.py prepare \
  --as-of YYYY-MM-DD --scope /approved/scope.json \
  --services /approved/services.json --package portfolio-hedge-reviewer \
  --output-directory /approved/checkpoint

python3 -B tools/asset_management_external_acceptance.py check \
  --as-of YYYY-MM-DD --plan /approved/checkpoint/plan.json \
  --records /approved/observations.json --output-directory /approved/report
```

The `observations-template.json` from preparation is a valid empty packet. Populate it only from retained evidence, using paths below the observations file's directory. `scope-template.json` and `external-acceptance-services-template.json` retain explicit unknowns until an authorized owner supplies them. The checker requires a stable local tree and rechecks referenced evidence and package/control hashes before producing its report. It is not atomic protection against hostile concurrent writes.

A zero exit code means the packet was processed, including cases that are missing or failed. Read the report statuses; it is never an acceptance or release decision. Even a structurally complete packet labeled institutional/captured-live remains `supplied-capture-unverified`, with `external_acceptance: not-established`, `deployment_authorized: false` and zero live tests executed by this checker.

## Local validation and actual work remaining

The new synthetic tests exercise all eight gateway cases, five engine cases and three owner capture contracts, plus false-pass, scope, version, content, conflict, chronology and path challenges. Run:

```sh
python3 -B -m unittest discover -s tools -p 'test_asset_management_external_acceptance.py' -v
```

These tests use `.invalid` endpoints and injected transport; they neither contact an engine nor prove live revocation/recovery. The remaining external work is provision the real target and owners, execute the 16 applicable operational cases, resolve failures, obtain professional decisions and run the institution's deployment acceptance. The current packet deliberately contains no invented institution, target, credential, source truth, reviewer or approval.
