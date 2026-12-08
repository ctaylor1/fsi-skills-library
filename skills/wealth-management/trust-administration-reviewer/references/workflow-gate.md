# Complete work-folder handoff

Use this check after separate source-field and draft review. A clean recipient
draft alone does not establish access boundaries for its supporting work. The
check covers every file in a dedicated work folder, including hidden files and
diagnostic receipts. It does not send anything or authenticate a person.

## Prepare useful evidence without inventing facts

Use the native tool when the supplied evidence fits its documented schema.
Preserve unsupported ownership, currency, priority, review dates and policy
requirements as unknown. If only one calculation depends on an unknown, retain
the other supported results and identify the missing dependency.

For calculations in a separate JSON artifact, use the evidence bundle helper:

```sh
python scripts/evidence_gate.py bundle --artifacts artifacts.json > candidate.json
```

`artifacts.json` maps exact local artifact addresses to their unchanged JSON
objects. The result is one candidate with `artifacts` as its top-level key.
An address is a local reference, not proof that an upstream artifact existed.
Retain original source artifact IDs, issue codes, assignees and unresolved status
inside the values. Every leaf still requires separate field review; calculations
reference reviewed operand pointers in this same candidate. Do not treat a saved
calculation or a successful native validator as source evidence.

Keep locally generated workflow metadata in the narrow `local_metadata` schema
described in [evidence-gate.md](evidence-gate.md). It cannot establish financial
facts, source provenance, completed reviews or access permissions.

If a content block references a whole container, prepare an expanded plan before
draft review with `quality_gate.expand_plan_claims(candidate, inventory, plan)`.
This returns exact leaf addresses under the requested path; it does not guess an
alias or fetch a value from an unreviewed file. Review and bind the expanded plan.

## Inventory the complete folder

Keep scripts and unrelated files outside this dedicated work folder. Place the
actual source packet, candidate, inventory, field review, audience request, content
plan, draft review, combined quality receipt and recipient draft inside it. Include
every additional calculation, working note and output in the same inventory.
Additional JSON artifacts must match their complete value under
`candidate.artifacts[artifact_id]`; additional text files must match an object
`{"text": "exact file text"}` there. Their leaves require the same field review,
and access rows must retain the reviewed source dependencies. An additional
recipient draft needs its own complete reviewed workflow; one draft review cannot
clear multiple recipient files.

The P7 finalizer below prepares these controls from explicit declarations and
actual completed file bytes. The manual file-map contract remains compatible.
Do not save an extra access receipt after inventorying the folder: it would be
an undeclared file. The final workflow receipt embeds the access diagnostics.

The compatible manual `files.json` format is:

```json
{
  "schema_version": "wealth-workflow-files-v1",
  "roles": {
    "candidate": "candidate-1", "sources": "sources-1",
    "inventory": "inventory-1", "field_review": "field-review-1",
    "request": "request-1", "plan": "plan-1",
    "draft_review": "draft-review-1", "quality_receipt": "quality-1",
    "rendered": "recipient-draft-1"
  },
  "files": {
    "candidate-1": "candidate.json", "sources-1": "source-packet.json",
    "inventory-1": "inventory.json", "field-review-1": "field-review.json",
    "request-1": "request.json", "plan-1": "plan.json",
    "draft-review-1": "draft-review.json", "quality-1": "quality-receipt.json",
    "recipient-draft-1": "recipient-draft.md"
  }
}
```

Each required role uses a distinct actual file. `files` includes any extra work
files as additional entries. Paths are normalized relative paths within the folder;
aliases, symlinks, path escapes, missing files and extra files fail the check.

Create `manifest.json` using the artifact-access manifest in
[audience-gate.md](audience-gate.md). Hash the actual file bytes. Assign explicit
registered people to every artifact and to the manifest itself. Each manifest
row uses its exact ID from `files`. Required classifications are:

| Files | Classification | Required source dependencies |
| --- | --- | --- |
| Candidate, source packet, request, plan | `working-input` | Every source in the packet |
| Inventory, field review, draft review, quality receipt | `diagnostic-receipt` | Every source in the packet |
| Recipient draft | `recipient-draft` | Every source used in its reviewed projection |
| Additional calculations | `calculation-output` | All direct and transitive sources |
| Additional notes | `working-input` | All direct and transitive sources |

The complete workflow evidence conservatively inherits the full packet scope.
If no named person can access all of it, obtain correctly scoped supplied packets
and prepare separate work folders. Never expand a permission or omit a restricted
source to obtain a passing manifest.

The rendered draft's access list includes its exact requested audience and may
also name permitted internal reviewers. These are different facts: authorized
access does not assert that a reviewer is an intended delivery recipient. The
manifest and control receipt need a named audience authorized for the complete
packet and all included artifacts. `files.json`, `manifest.json` and the final
workflow receipt inherit that control audience. Their filenames, hashes and
existence are themselves restricted metadata.

## Prepare and finalize actual files

Finish all nine role artifacts and any separately reviewed supporting artifacts
**before** finalization. Keep the declaration recipe and implementation scripts
outside the dedicated folder. Never infer readers, source dependencies, roles or
classifications from a filename or a reassuring status label.

`prepare_workflow(directory, declaration, files="files.json",
manifest="manifest.json", receipt="workflow-receipt.json")` reads the full actual
folder and returns `status: prepared-unreviewed`, `file_map`, `access_manifest`,
`control_files` and the named control audience. It writes nothing. The three
control paths must be distinct and absent; every existing file, including hidden
files and diagnostic receipts, must have exactly one declaration. Its checks cover
actual-byte hashes, explicit classifications and declared source/access closure.
Its `semantic_review_status: not-assessed` is deliberate: a declaration and a
generated manifest are not independent semantic review of their contents.

The exact declaration schema is:

```json
{
  "schema_version": "wealth-workflow-declarations-v1",
  "manifest_id": "local-handoff-1",
  "as_of": "2026-11-06",
  "authorized_recipient_ids": ["advisor-A"],
  "roles": {
    "candidate": "candidate-1", "sources": "sources-1",
    "inventory": "inventory-1", "field_review": "field-review-1",
    "request": "request-1", "plan": "plan-1",
    "draft_review": "draft-review-1", "quality_receipt": "quality-1",
    "rendered": "recipient-draft-1"
  },
  "artifacts": [
    {
      "artifact_id": "candidate-1",
      "path": "candidate.json",
      "classification": "working-input",
      "authorized_recipient_ids": ["advisor-A"],
      "source_ids": ["S1", "PRIVATE"],
      "depends_on_artifact_ids": []
    }
  ]
}
```

The example shows one artifact-row shape, not a complete passing declaration.
Supply a row with exactly those six fields for **every** actual artifact,
including all nine distinct role IDs above. There is no supplied hash field:
the preparer hashes the actual file bytes. The named control readers must be
registered people permitted for every packet source and every included artifact.
Source permissions and their dates come from the detached supplied packet, not
this recipe. The recipe's `as_of` must equal the actual audience request's date.

`finalize_workflow(directory, declaration, files="files.json",
manifest="manifest.json", receipt="workflow-receipt.json")` performs preparation,
creates the new file map and access manifest exclusively, runs `check_workflow`,
creates the **single** final workflow receipt exclusively, and reconstructs it
from the folder again before returning success. The final receipt embeds the
access receipt; no extra access-receipt sidecar is produced. All three control
files use mode `0600`. This is a local storage mode, not authentication of named
people or enforcement of their real identities.

```python
import workflow_gate

# declaration is an explicit supplied mapping; artifacts already exist in work.
result = workflow_gate.finalize_workflow("work", declaration)
assert result["status"] == "reviewed-workflow-draft"
```

The CLI reads the strict JSON recipe outside the dedicated folder:

```sh
python scripts/workflow_gate.py --directory work --declaration handoff-declaration.json
python scripts/workflow_gate.py --directory work --verify
```

Existing controls are never overwritten. A missing review, unreviewed additional
artifact, changed bytes, extra file, alias, invalid role or permission gap blocks.
On failure, original artifacts and any partially created controls remain on disk;
the tool never cleans up, deletes or silently repairs them. A receipt left by a
failed final readback is not a successful handoff. Inspect the failure privately,
then explicitly prepare an authorized corrected copy or new folder; do not treat
the partial state as clearance or automatically remove evidence to make it pass.

Preparation detects changes during its snapshot; finalization independently
checks bytes again after preparing controls and after writing the final receipt.
An earlier preparation is stale if an artifact changes, even if its declared
people/classification stay the same. Regenerating fresh hashes cannot clear an
altered draft, source or candidate whose separate review bindings are stale.
Access/classification declarations themselves remain supplied assertions rather
than authenticated grants. They do not replace the detached packet's permissions.

Use a separate complete folder and separate actual-draft review for each report,
even if two reports have the same recipient set. Preparation may inventory an
explicitly declared additional diagnostic, but final checking still requires it
to be present unchanged in the separately reviewed candidate. It is not silently
exempt because its name contains `receipt` or because another tool generated it.

## Final check and readback

```sh
python scripts/workflow_gate.py --directory work
python scripts/workflow_gate.py --directory work --verify
```

The first command creates a new `workflow-receipt.json` only on success, with
owner-only local file permissions. The second reconstructs the checks from all
actual files and compares the saved receipt. Existing outputs are never replaced.
Use optional `--files`, `--manifest`, and `--receipt` for distinct relative control
filenames. A failed check emits a generic message without restricted identifiers.

Success means `reviewed-workflow-draft`: recorded semantic reviews are complete,
the actual recipient bytes match, and all declared access assignments pass. It is
not professional approval, source authentication, identity authentication, access
enforcement, delivery authorization or an executed action. Storage permissions
and delivery enforcement belong to the deployment environment. Older P5 checks
remain usable, but their success alone is not P6 whole-folder clearance.
The checker reads and rechecks a local snapshot; it does not lock the folder or
provide an atomic guarantee against changes after verification. Reverify the
actual files before handoff and enforce storage/delivery access in the host.

If a separate review or permission is missing, retain a clearly pending draft in
the authorized work area. Do not fabricate a reviewer or access grant to make the
workflow executable. Supported analysis should remain useful while dependent
conclusions and broader handoffs remain pending.
