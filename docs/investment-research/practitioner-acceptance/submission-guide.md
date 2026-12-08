# Prepare and submit practitioner evidence

Run these commands from the repository root using Python 3.10 or newer. Use new
destinations for every round. The dates below describe this preparation; use the
actual assessment date for a later round.

```sh
python3 -B tools/run_ir_readiness_portable.py --output /private/tmp/ir-practitioner-software-20261106.json
python3 -B tools/prepare_ir_practitioner_acceptance.py --as-of 2026-11-06 --portable-report /private/tmp/ir-practitioner-software-20261106.json --output-directory /private/tmp/ir-practitioner-review-20261106
```

The preparer refuses an existing destination or software evidence that does not
match the installed package/control snapshot. It preserves all declaration text,
adds separate current expectations for four stale routing cases, and writes blank
review forms. An exit of zero establishes preparation/readback, not practitioner
acceptance. The review plan and rubric are proposed until adopted by the actual
owners. The packet records hashes for the preparation tools and materials separately
from the unchanged Phase 5 software snapshot.

## Complete a real review round

1. Copy the proposed packet to a new controlled review-round directory. Retain the
   original preparation, then complete the pilot selection and reviewer roster.
   Create a separate case directory and case manifest for each chosen source case.
2. Fill the scope, source register, case-review and run-observation worksheets.
   Their `draft` schema names deliberately distinguish blank worksheets from
   submitted evidence. Keep independent benchmarks and grading notes in a separate
   reviewer-controlled location that is not exposed to the task executor. Retain
   actual chronology/identity evidence alongside hashes.
3. Perform the [protocol](protocol.md), preserve all attempts and findings, and
   record the actual decision through the institution's process. An uncompleted
   rubric, unsigned decision or unexplained exception remains unresolved.
4. Prepare copied submission records using the existing
   [receipt contract](../acceptance/receipt-schema.json). For each package and gate
   actually reviewed, supply its snapshot `content_sha256`, all 16 exact scope
   fields, actual reviewer name/role/authority basis, review/effective/expiry dates,
   decision, rationale, evidence kind, evidence paths/digests/locators and unresolved
   issues. Appropriate practitioner evidence commonly concerns `quality`,
   `evaluations` and `human-acceptance`; it does not fill other owners' gates.

Never invent reviewer identities, an acceptance decision, expiry date, numerical
tolerance, zero duration or source rights to make a record complete. Keep the raw
worksheet and supporting artifacts even after converting it to a submission packet.
Worksheet scores and findings are attached evidence; they are not additional fields
in the existing receipt schema. The empty `forms/review-records.json` contains no
reviews and is safe as a starting container.

## Measurements and family boundaries

The run worksheet records context, case variant, condition order and measurement
method in addition to the existing observation fields. Keep that worksheet as
evidence. To submit a genuine R01–R27 observation, copy only the fields required by
the [observation contract](../acceptance/observation-schema.json) into an observation
packet with the current snapshot hash. The row fields are `run_id`, `package`,
`content_sha256`, `scope`, `observed_on`, `evidence_kind`, `task_family`, `task_id`,
`condition`, `output_status`, `measurements` and `evidence`. Use a unique run ID and
a task ID that identifies the same frozen task/variant in both conditions.

Only actual measured values replace null. Cost amount/currency are supplied together;
cost and timing evidence must identify what was included. Failed, partial, blocked
and repeated attempts remain separate rows. Supplemental package cases outside the
27 families keep their measurements in receipt evidence attachments, rather than
using a false R-family label. The existing observation checker does not validate
those supplemental task families or infer paired uplift for any family.

## Produce the scoped dossier

For example, after actual R10 review, place completed `scope.json`, `reviews.json`,
and optionally `observations.json` in a new `review-round/r10/` directory. Keep the
evidence files underneath that directory with relative paths. From the repository
root run:

```sh
python3 -B tools/check_ir_readiness.py --as-of 2026-11-06 --package three-statement-model-builder --scope review-round/r10/scope.json --records review-round/r10/reviews.json --observations review-round/r10/observations.json --portable-report /private/tmp/ir-practitioner-software-20261106.json --output-directory review-round/r10/dossier
```

Omit `--observations` when there is no compatible observation packet. Use separate
dossiers when package/method/subject scope differs. All evidence paths are relative
to their input packet; paths must stay contained, reference regular files, and
match retained hashes and locators. Use newly collected software evidence after
any source change. A mismatch requires a newly bound round, not a rewritten old
snapshot or retrospective assertion that earlier work used new files.

Inspect `readiness.json` and `report.md`; a successful command can contain negative
or unresolved findings. Accepted-looking records remain `supplied-unverified`.
The institution must authenticate the actual people, original sources and decision.
After that scoped practitioner decision, three external gate types remain:
institutional acceptance, deployment readiness and specific-action authority.
Until then, all four remain open.
