# Declared-recipient projection and working-artifact access

`audience_gate.py` produces one draft for an exact set of people. It is a pure,
standard-library component with a small local CLI. It neither delivers a draft
nor grants access to a system. It does not accept a generic “internal” audience,
an all-audiences output bundle, a model-authored permission policy, or a raw
Markdown replacement for its controlled rendering.

This gate addresses declared audience separation. It must be composed with the
evidence gate and independent semantic review before any claim-release decision.
Passing it alone means **pending human review**, not approved for distribution.
P6 also checks the complete working-artifact inventory through a separate exact
person access manifest. A legacy `operator-only` receipt label is never an access
grant: receipts, manifests and other diagnostic files need named people too.

## Detached inputs

All inputs are JSON. IDs are case-sensitive concrete identifiers (1–128 ASCII
letters, digits, or `_.:@/-`, beginning with a letter or digit). Reserved generic
identifiers such as `internal`, `public`, `reviewers`, `all`, and `*` are rejected.
Calling an actual group `person` does not make it a verified individual: the
registry is an operator assertion, not an authentication mechanism.

The request has exactly these keys:

```json
{
  "schema_version": "wealth-audience-request-v1",
  "request_id": "review-heath",
  "as_of": "2026-10-04",
  "recipient_ids": ["H-A", "H-B"]
}
```

The source packet is supplied separately from generated content. The unchanged
raw `content` and `reference` strings are the evidence gate's citation targets.
Additional top-level and source-row metadata, including genuinely supplied typed
source values, is permitted and included in the private input hash. It is never
automatically included in recipient output.

```json
{
  "schema_version": "wealth-source-packet-v1",
  "packet_id": "source-heath",
  "recipients": [
    {"recipient_id": "H-A", "kind": "person"},
    {"recipient_id": "H-B", "kind": "person"},
    {"recipient_id": "Mira", "kind": "person"}
  ],
  "sources": [
    {
      "source_id": "MEETING",
      "reference": "Meeting minutes, October 3, 2026",
      "content": "No portfolio decision was made.",
      "access": {
        "allowed_recipient_ids": ["H-A", "H-B", "Mira"],
        "effective_date": "2026-10-01",
        "valid_until": "2026-10-31"
      }
    }
  ]
}
```

Recipient rows have exactly `recipient_id` and `kind: "person"`. Every source
requires `source_id`, `reference`, `content`, and `access`. The access object has
exactly `allowed_recipient_ids`, `effective_date`, and `valid_until`. An empty
grant list explicitly denies everyone. Dates are real ISO calendar dates and the
interval is inclusive. Access applies to the whole source, including its ID and
reference; a finer-grained permission requires separately scoped source records.

Every listed recipient must exist in the detached registry. Unknown requested
people, unknown people in grants, duplicate IDs, missing permission metadata,
invalid dates, or ambiguous shapes stop projection, including when the malformed
source is unused. An explicit expired or future grant is valid metadata but does
not authorize the source on the requested day. Source ownership, professional
role, public availability, and possession of a document never imply permission.

The generated content plan has exactly `schema_version` and `blocks`. Every block
has exactly the six keys below. `source_ids` and `claim_ids` must be nonempty;
`depends_on_block_ids` may be empty. Lists have no duplicate IDs.

```json
{
  "schema_version": "wealth-audience-plan-v1",
  "blocks": [
    {
      "block_id": "meeting-outcome",
      "heading": "Meeting outcome",
      "text": "No portfolio decision was made.",
      "source_ids": ["MEETING"],
      "depends_on_block_ids": [],
      "claim_ids": ["/meeting/outcome"]
    }
  ]
}
```

`claim_ids` are JSON Pointer strings into the separately reviewed candidate.
Escaped segments `~0` and `~1` are supported. This component checks pointer syntax,
not resolution or claim coverage. The composing gate must require evidence claims
for all rendered assertions and verify that each claim's evidence sources are a
subset of the block's explicit/transitive sources. A text block, its heading, and
any derived summary/count must declare **all** contributing dependencies.
Omitting a semantic dependency is not detectable from graph structure alone.

## Projection and artifacts

For each block, the gate computes all transitive source dependencies. A block is
included only when every requested person has a current grant on every source in
that closure. Cycles, missing dependencies, and unknown sources stop projection.
An entirely excluded plan returns a generic failure, not an empty approved draft.
An iterative graph walk supports long chains without a recursion-depth failure.

The safe `projection` has `schema_version: "wealth-audience-projection-v1"`, sorted
`recipient_ids`, original-order included `blocks`, and sorted `sources`. A public
block contains only `heading`, `text`, and the used transitive `source_ids`. The
used-source registry contains only `source_id` and `reference`. It contains no
unused sources or grants. It never adds excluded topic labels, block IDs, claim
pointers, hidden counts, hidden-source IDs, input hashes, or the raw source packet.

The rendered Markdown has a fixed draft heading and human-review notice, the
exact recipient IDs, the included text, citations, and the used-source registry.
Author-supplied HTML, Markdown links, images, and comments render as literal text.
This prevents markup injection; it does not make unsupported plain text true.

For otherwise valid inputs, adding, changing, or removing inaccessible sources
and their inaccessible blocks leaves both public projection and rendered bytes
unchanged, provided the permitted content and its declared dependencies are
unchanged. The private receipt changes because the full input hashes change. A
new malformed record fails closed rather than being silently ignored.

The separate **legacy projection receipt** binds canonical SHA-256 hashes of the full
request, detached packet, content plan, and public projection, plus the SHA-256 of
the exact rendered UTF-8 bytes. It also carries included block IDs and claim
pointers for composition. Never append this receipt to recipient drafts or use it
as a recipient-facing sidecar. Its `visibility: "operator-only"` field is a legacy
classification, not a named permission assignment. It discloses internal metadata and input-change
signals. Its status is `declared-audience-projection-checked`; it explicitly says
permission authentication, semantic dependency completeness, and deployment
access enforcement are `not-established`.

## Exact-person working-artifact manifest

`check_artifact_access(manifest, source_packet, artifact_bytes)` validates a
complete declared inventory against the actual bytes and detached source grants.
It returns a restricted access receipt or raises `GateError`. It does not read
files, discover omitted files on disk, or select permitted fragments from an
unauthorized file. A file with a broader audience fails as a whole. The caller
must enumerate every generated report, structured input, calculation, diagnostic
receipt and working sidecar in its chosen work scope; an extra or missing entry
in the actual bytes map fails. Source packets and independent review records can
use the `working-input` classification; their operational roles remain the
composing workflow's responsibility.

The manifest has exactly these fields:

```json
{
  "schema_version": "wealth-artifact-access-manifest-v1",
  "manifest_id": "review-heath-files",
  "classification": "artifact-access-manifest",
  "as_of": "2026-11-05",
  "source_packet_sha256": "<canonical SHA-256 of the detached packet>",
  "authorized_recipient_ids": ["Mira"],
  "artifacts": [
    {
      "artifact_id": "joint-draft",
      "classification": "recipient-draft",
      "content_sha256": "<SHA-256 of the exact file bytes>",
      "authorized_recipient_ids": ["Mira", "H-A", "H-B"],
      "source_ids": ["MEETING"],
      "depends_on_artifact_ids": []
    }
  ]
}
```

The angle-bracket values above describe the schema; real inputs require lowercase
64-character SHA-256 strings. `artifact_bytes` is a Python mapping from the exact
artifact IDs to `bytes`, with precisely the same IDs as the manifest inventory.
File whitespace, line endings and encoding bytes are covered; parsing JSON and
rehashing an equivalent object cannot substitute for the actual file hash.

Each row has exactly the six shown fields. Classifications are
`recipient-draft`, `working-input`, `calculation-output`, or `diagnostic-receipt`.
Rows require unique concrete artifact IDs, a valid actual-content hash, and a
nonempty unique set of people registered as `kind: "person"` in the detached
packet. Generic role labels, including `operator-only`, cannot serve as people.
Classification does not grant access or establish that the declared role matches
the file's meaning; the composing workflow must check known control-file roles.

Every direct source ID and artifact dependency must exist. A derived file may
have an empty direct `source_ids` list only when its artifact dependencies supply
sources. All files require a nonempty transitive source closure. Cycles fail;
long chains are traversed iteratively. Every named recipient must have a current
grant on every source in that closure **and** be within the declared audience of
each dependency artifact. A broader source grant does not by itself declassify
a narrower working artifact. A diagnostic receipt must explicitly name every
source in its packet, including unused sources, because full-packet bindings and
diagnostics expose change signals and restricted metadata.

The manifest itself has an exact authorized recipient set. Those people must
be within every included artifact's set and have current grants on **every**
packet source. The returned access receipt has the same set and full source
dependencies. Neither control artifact can be passed to the union of all listed
audiences. For a private facilitator record permitted only to one person and a
trust record permitted only to different people, there is no common authorized
control audience: separate the source-scoped packets, manifests and review flows.
Do not replace the empty intersection with an “internal” or “operator” label.

The access receipt uses `wealth-artifact-access-receipt-v1` and declares its
`diagnostic-receipt` classification, sorted authorized people, as-of date, full
source IDs, canonical manifest/packet hashes and each artifact's actual content
hash, classification, recipients, direct artifact dependencies and closed source
dependencies. Status `declared-artifact-access-checked` is not evidence clearance
or delivery approval. Human review is required; action is false and delivery is
`not-delivered`. Permission authentication, semantic dependency completeness and
deployment access enforcement remain `not-established`.

`validate_artifact_access(manifest, source_packet, artifact_bytes)` returns
restricted errors for the same checks. Supplying a fourth argument additionally
reconstructs the existing access receipt exactly; omitted receipt means validate
access only, while explicit `None` is an invalid receipt. Typed substitutions,
changed bytes, altered grants, stale dates and copied sidecars fail reconstruction.
The manifest/access receipt do not recursively hash themselves. They are bound
by exact reconstruction and can be externally hashed by the caller's retention
record. A caller that excludes manifest, filemap or final access receipt from the
file inventory must handle only those defined controls separately, bind their
actual bytes, and enforce the same named control audience; arbitrary unlisted
sidecars must never inherit an exception.

`tools/test_wealth_p6_audience.py:access_inputs()` supplies a runnable three-part
example: manifest, detached packet and actual bytes map. Its public draft,
private working input, derived calculation and full-packet diagnostic receipt
exercise recipient intersection and transitive restrictions.

This API validates supplied dependency declarations, not whether arbitrary prose
contains undeclared private material. Hashes prove bindings, not source truth or
permission authenticity. Independent semantic review must assess the completeness
of every file's source and artifact dependencies. Exact named people are still
operator-supplied assertions, not authenticated identities. Local `0600` file mode
does not authenticate recipients or enforce application delivery permissions.
Storage, reader identity, retention, transport and delivery controls belong to
the deployment. Keep detailed errors inside the same restricted control scope;
only `GateError.public_message` is safe as a generic failure response.

## APIs and CLI

- `project(request, source_packet, content_plan)` returns
  `{projection, rendered_markdown, receipt}` or raises `GateError`.
- `validate_projection(request, source_packet, content_plan, bundle)` returns a
  list of internal errors. It reconstructs and compares the entire bundle.
- `validate_rendered(request, source_packet, content_plan, rendered_bytes, receipt)`
  returns internal errors. It reconstructs the actual expected bytes and receipt;
  copying a receipt or recalculating only a sidecar hash cannot bless edited text.
- `GateError.errors` and exception details are operator-only.
  `GateError.public_message` is always the generic failure message.

The projection APIs and CLI retain their existing shape. They do not on their own
invoke the working-artifact access check. A final workflow must check both actual
recipient rendering and the complete separately retained artifact inventory;
calling a legacy projection command is not P6 working-file clearance.

`tools/test_wealth_p5_audience.py:inputs()` returns a runnable `(request, packet,
plan)` example with household recipients, two advisors, a private source, and a
derived block that inherits the private dependency. Importing the test module
does not execute its checks or alter `sys.path`.

```sh
python3 -B shared/wealth-quality/audience_gate.py render \
  --request request.json --source-packet source-packet.json --plan plan.json \
  --rendered household-draft.md --receipt operator-only-receipt.json

python3 -B shared/wealth-quality/audience_gate.py validate \
  --request request.json --source-packet source-packet.json --plan plan.json \
  --rendered household-draft.md --receipt operator-only-receipt.json

python3 -B tools/test_wealth_p5_audience.py
```

The CLI refuses aliases among its inputs and two output files, including symbolic
and hard links, and never overwrites existing output. Exclusive creation protects
against substitution during file creation; local output mode is `0600`. Permission
denial happens before output creation. A filesystem failure can leave an empty or
partial local file, which cannot pass reconstruction validation. Caller-controlled
directories, secure retention, identities, source-grant authenticity, transport,
and recipient delivery controls remain deployment responsibilities. The CLI emits
only a generic failure message, never internal source details. No external action
or communication is performed.
