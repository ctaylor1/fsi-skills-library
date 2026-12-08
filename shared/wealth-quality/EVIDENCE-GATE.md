# Detached structured-assertion evidence gate

This standard-library component addresses the P4 gap between a structurally valid
input and the raw evidence supporting its fields. It does **not** read natural
language for entailment. A separate reviewer records that judgment. Hashes, exact
quotes, names and an independence flag do not authenticate that reviewer or turn
their judgment into professional certification.

Use it before a native wealth workflow and retain all four detached inputs. It
does not replace native schema/calculation validation, audience permission review,
source authentication or institution-specific professional acceptance. Receipt and
inventory content can reveal restricted facts; keep both in the private review
workspace. They are not client deliverables.

## API and command line

`make_inventory(candidate, packet, producer_id)` returns a deterministic inventory.
`bundle_artifacts(artifacts)` optionally combines JSON objects under their exact
supplied local addresses; it creates no source, origin ID, review or approval.
`render_formula(candidate, derivation, result)` renders a named operation and its
exact scalar operands/result. `render_text(candidate, text_template)` renders
explicit scalar references and literal text. These are preparation helpers, not
review or evidence checks; pass their outputs through a newly bound review.
`check(candidate, packet, inventory, review)` returns a receipt.
`validate_receipt(receipt, candidate, packet, inventory, review)` returns errors by
full reconstruction. Invalid JSON types/oversized inputs raise `ValueError` in the
API. Structural review or support failures produce a blocked receipt.

```sh
python3 evidence_gate.py inventory --candidate candidate.json --sources packet.json --producer extractor-A > inventory.json
# A separate reviewer reads the raw packet and candidate and supplies review.json.
python3 evidence_gate.py check --candidate candidate.json --sources packet.json --inventory inventory.json --review review.json > receipt.json
python3 evidence_gate.py validate --candidate candidate.json --sources packet.json --inventory inventory.json --review review.json --receipt receipt.json
# Optional: mapping.json maps local artifact addresses to supplied JSON objects.
python3 evidence_gate.py bundle --artifacts mapping.json > candidate.json
```

`check` exits 0 for `reviewed-for-draft`, 1 for blocked, 2 for invalid file/JSON
input. `validate` checks receipt integrity, so a faithfully reconstructed **blocked**
receipt can validate successfully; consumers must also inspect its status.
All commands support `--help`, accept explicit local paths, and emit JSON to stdout.
They perform no network or business-system operation. JSON duplicate object keys,
nonfinite numbers and inputs over 8 MB are rejected. Limits are engineering bounds,
not financial or regulatory thresholds.

## Detached source packet

```json
{
  "schema_version": "wealth-source-packet-v1",
  "packet_id": "raw-7",
  "recipients": [{"recipient_id": "advisor-A", "kind": "person"}],
  "sources": [{
    "source_id": "S1",
    "reference": "Custody extract; record owner; dated reference",
    "content": "Account IRA-N is described only as a spouse IRA.",
    "data": {"account_id": "IRA-N"},
    "access": {
      "allowed_recipient_ids": ["advisor-A"],
      "effective_date": "2026-10-04",
      "valid_until": "2026-10-31"
    }
  }]
}
```

Source IDs are unique; reference/content remain untouched nonempty strings.
Optional `data` must be genuinely supplied raw structured data, not a model-created
extraction relabeled as authoritative evidence. The entire packet, including
audience/access metadata and any additional fields, is hashed. This component
does not interpret permission grants; the audience gate does that separately.
Changing any source text, metadata or permission invalidates the detached review.

## Inventory and reviewer decision contract

Candidate is a nonempty JSON object. Inventory covers **every scalar leaf, null
and empty list/object**, not a model-selected subset. JSON Pointers are claim IDs:
`/accounts/0/account_id`, `/upstream_issues`, `/engagement/capacity`. Escapes use
RFC 6901 `~0` and `~1`. Inventory fields contain `claim_id` and `value_sha256`;
its producer identity, candidate/source hashes and full ordered field inventory
are bound by `inventory_sha256` (hash of the inventory excluding that digest key).
An empty issue list is an assertion needing support, not an automatic exemption.

Review schema:

```json
{
  "schema_version": "wealth-evidence-review-v1",
  "candidate_sha256": "copy from inventory",
  "source_packet_sha256": "copy from inventory",
  "inventory_sha256": "copy from inventory",
  "reviewer": {
    "reviewer_id": "reviewer-B",
    "kind": "human",
    "independent_from_producer": true
  },
  "reviewed_at": "2026-10-04T12:00:00Z",
  "review_reference": "separately-retained-review-record",
  "decisions": [{
    "claim_id": "/account_id",
    "classification": "supported",
    "verdict": "supported",
    "subject_check": "matched",
    "field_check": "matched",
    "rationale": "Specific account identity matches the raw custody record.",
    "evidence": [],
    "value_binding": {"source_id": "S1", "pointer": "/data/account_id"}
  }]
}
```

One decision per inventoried field, with no duplicates or extra paths, is required.
The reviewer ID must differ from the producer, and declared independence must be
true. This detects explicit self-review; aliases, dishonest declarations,
qualifications and institutional authority remain unauthenticated. The timestamp
is a supplied timezone-aware review-record timestamp, not an independent time attestation.

- `classification`: `supported`, `derived`, `unknown`, `local-label`,
  `local-metadata`, `packet-metadata`, `local-reference`, `formula-text`, or
  `templated-text`. P7 adds the last three explicit representation classes;
  existing v1 decisions and the narrow legacy `local-label` contract remain valid.
- `verdict`: only `supported` clears a field. `unsupported`, `unreviewed`, absent or
  any other verdict blocks it. For unknowns, supported means the null/uncertainty
  representation is appropriate, not that a missing fact was established.
- `field_check` must be `matched`; `subject_check` must be `matched` for supported
  or derived facts. Unknown/local labels may use `not-applicable`. Mismatch or
  unreviewed alignment blocks. These are the reviewer's judgments, not NLP results.
- `evidence` is always a list. Each exact citation has `source_id`,
  `field: content|reference`, `start`, `end`, `quote`. Indices are zero-based Unicode
  character offsets, end-exclusive. Quotes must match the detached source exactly.
- Optional `value_binding` compares exact JSON type and value at a raw source
  pointer. `true` is not `1`, and string `"100"` is not number `100`. This checks
  equality, not that the selected source field means the intended candidate field.
- Optional `packet_binding: {"pointer": "/packet_id"}` is available only to
  `packet-metadata`, subject to the restricted identity/reference rules below.
- `local_binding`, `formula_binding` and `text_template` belong only to their
  respective new classes. Attaching one to a factual decision does not bypass
  that decision's evidence contract.

Supported claims require citations or a typed value binding. A generic IRA sentence
does not establish tax-deferred treatment; the semantic reviewer must reject that
claim. If a reviewer falsely marks the inference supported, exact-span software
cannot detect the false semantic judgment. The regression suite demonstrates this
limit explicitly; this component alone does not close behavioral Q0 acceptance.

Unknown requires the candidate's actual JSON `null`; no conversion from
`none-recorded`, empty list, false, zero or guessed classification is performed.
Unknowns may cite the inspected context. Local labels are limited to string-valued
`schema_version`, `request_id`, `mode`, `goal_id`, `objective_id`, `item_id`,
`row_id`, `draft_id`, and `label` fields. They do not become source IDs, actual
account/household identities, priorities, review attribution or approval records.
Native validation still checks schema versions/modes. A reviewer must also detect
misuse of a permitted label to smuggle an authoritative statement.

### Locally generated metadata

Use a dedicated top-level namespace, rather than relabeling financial or client
facts as local values. Each leaf still needs a separate reviewer decision with
`classification: local-metadata`, supported verdict, matched field check and an
appropriate subject check. This namespace has a fixed schema:

```json
{
  "local_metadata": {
    "schema_version": "wealth-local-metadata-v1",
    "artifact_kind": "review-packet",
    "label": "Working transaction comparison",
    "working_as_of": "2026-11-05",
    "delivery_status": "not-delivered",
    "file_references": [
      {"path": "working/input.json", "role": "candidate"},
      {"path": "resources/raw.json", "role": "source-packet"}
    ]
  }
}
```

Only `schema_version` is required. The other permitted fields are:

- `artifact_kind`: `working-extraction`, `calculation-support`, `review-packet`
  or `recipient-draft`.
- `label`: a nonempty string of at most 200 characters. This is a local display
  label, not evidence of any fact contained in its wording.
- `working_as_of`: an ISO `YYYY-MM-DD` declaration about the working artifact,
  not a source-observation, review-completion or legal-effective date.
- `delivery_status`: exactly `not-delivered`, a declared working posture, not an
  authenticated observation of a delivery system.
- `file_references`: zero to 1,000 objects with exactly a relative local `path`
  and `role` (`candidate`, `source-packet`, `calculation`, `content-plan` or
  `working-draft`). URLs, absolute paths and parent traversal are rejected.
- `basis_point_definition`: exactly
  `1 basis point = 1/10000; arithmetic convention.` This fixed mathematical
  definition is not a client/source fact and cannot feed financial arithmetic.
- `labels`: zero to 1,000 objects with exactly `kind` and `value`, as specified
  in the P7 local-reference contract below.

No additional fields or nested factual extensions are allowed under this
classification. A path/role declares an intended local association; the gate does
not open that path or prove the file exists, matches a source, or is approved for
sharing. Retain original file bytes and verify them separately before handoff.
Reviewer attribution, client/account identity, upstream origin IDs, amounts,
currency, priorities, permissions and approval assertions do not become local
metadata. They must retain their appropriate sourced/unknown treatment elsewhere.

Local-metadata rows carry `assurance: reviewed-local-declaration-only`; they cannot
feed derived financial calculations. An appropriate citation may retain sensitive
source context in their `source_ids`, which release composition must preserve.
Even a local label or filename can reveal client facts. The separate reviewer must
assess its wording and audience dependencies; the fixed schema is not a semantic
or privacy classifier. Old top-level ad hoc metadata is not silently exempted:
migrate it explicitly into this schema and obtain a newly bound inventory/review.

### Typed local labels and references

P7 does not add `heading`, `check_id` or `code` to the legacy label whitelist.
Instead register the local choice explicitly, then bind its presentation use:

```json
{
  "local_metadata": {
    "schema_version": "wealth-local-metadata-v1",
    "labels": [
      {"kind": "heading", "value": "Cost comparison"},
      {"kind": "check-id", "value": "costs"},
      {"kind": "issue-code", "value": "local-cost-review-open"}
    ]
  },
  "working_request": {"check_id": "costs"}
}
```

Every registry kind/value leaf needs a supported `local-metadata` decision. The
`/working_request/check_id` decision additionally uses:

```json
{
  "claim_id": "/working_request/check_id",
  "classification": "local-reference",
  "verdict": "supported",
  "subject_check": "not-applicable",
  "field_check": "matched",
  "rationale": "Local checklist organization; no firm requirement or completed review asserted.",
  "evidence": [],
  "local_binding": {"pointer": "/local_metadata/labels/1/value"}
}
```

The exact target leaf names are `heading`, `check_id`, and `code`, respectively.
Values must match the reviewed declaration. Heading values have 1–200 characters;
check/issue identifiers use lowercase letters, digits, underscores and hyphens,
start with a letter, and have at most 120 characters. Issue codes additionally
start with `local-`. They cannot replace a source-attributed issue code: targets
under `upstream_issues`, `upstream_findings` or `lineage`, or within any enclosing
object containing a nonnull `artifact_id`, `origin_artifact_id`,
`upstream_artifact_id` or `input_hash`, block. Object/array nesting does not erase
that attribution; the check includes every ancestor through the candidate root.
Use the ordinary sourced contract for genuine original identifiers and codes.

A label is only a local organization choice. A heading saying “approved,”
“unresolved,” or “review complete” also asserts a fact. Do not classify those
assertions as neutral local labels: migrate to neutral wording and retain the
status as separately reviewed content, or keep the field blocked. This requires
the semantic reviewer's judgment; the component does not infer truth from words
or detect a dishonest review. Label references inherit source dependencies from
both the declaration kind/value reviews and their own citations. Their assurance
is `reviewed-local-declaration-reference-only`; they cannot become arithmetic
operands or populate client identity, priority, approval, permission or origin
fields. Renaming an authoritative assertion into a label does not legitimize it.

Working dates belong in `/local_metadata/working_as_of`. This extension does not
exempt ad hoc `as_of` fields or convert working dates into observation, review or
effective dates. Migrations must record the old and new paths/values and obtain
new candidate, inventory, field-review and downstream-plan bindings.

### Detached packet identity and references

`packet-metadata` supports exact typed bookkeeping bindings without presenting
them as client facts. A decision uses `packet_binding` instead of `value_binding`
or `derivation`, and requires matched field **and** subject checks. Allowed pairs
of packet pointer and candidate leaf names are:

| Detached packet pointer | Candidate leaf name or containing array name |
| --- | --- |
| `/packet_id` | `packet_id` |
| `/schema_version` | `schema_version` |
| `/sources/N/source_id` | `source_id`, `source_ids` |
| `/sources/N/reference` | `reference`, `source_reference` |
| `/recipients/N/recipient_id` | `recipient_id`, `recipient_ids`, `authorized_recipient_ids` |

`N` is an exact zero-based array index. Recipient binding requires a unique,
explicit registry of people. A registered recipient ID does not grant permission:
the audience gate still checks each source's access metadata, audience and dates.
Packet bindings cannot populate an account/household ID, upstream artifact ID,
financial value, policy authority or permission. Raw source `data` and `content`
continue to use the existing factual binding or citation contract.

For example, a candidate `packet_context.packet_id` that exactly equals the
detached ID can use this decision (alongside the normal review envelope):

```json
{
  "claim_id": "/packet_context/packet_id",
  "classification": "packet-metadata",
  "verdict": "supported",
  "subject_check": "matched",
  "field_check": "matched",
  "rationale": "This field identifies this exact detached evidence packet, not an upstream business artifact.",
  "evidence": [],
  "packet_binding": {"pointer": "/packet_id"}
}
```

Receipt rows retain that binding and the assurance
`exact-packet-metadata-only-not-permission-or-client-fact`. Source-row bindings
inherit the specific source ID. Packet identity/schema and recipient identity
conservatively inherit **all** packet source IDs, preventing packet metadata from
becoming an unscoped disclosure shortcut. Packet-metadata cannot feed arithmetic.

Fields named `artifact_id`, `origin_artifact_id`, `upstream_artifact_id`, or
`input_hash` require an exact standalone identifier/hash span or exact typed raw
source value. A broad paragraph citation does not allow an invented origin.
Those values and `priority` cannot be derived. A mentioned upstream ID is attributed
source evidence only; it is not proof the original artifact exists or was validated.

## Derived values and safe projection

```json
{"operation":"difference","operands":["/gross_proceeds","/fee"],"unit":"USD"}
```

A derived decision adds `derivation` with that shape. Exact numeric operations are
`sum`, `difference` (two operands), `product`, `ratio` (two, nonzero denominator),
`mean`, `minimum`, `maximum`, `basis-points-amount` (two operands: amount then quoted
basis points), and `percentage-amount` (two: amount then quoted percent).
`round` takes one operand and explicit integer `places` 0–8, using ROUND_HALF_UP.
Explicitly rounded arithmetic and whole-date months are specified below. No code,
arbitrary expression, unbound literal assumption or implicit rounding is executed.
All operands must be already-supported/derived claims; cycles and unknown/local/
blocked dependencies fail. Decimal arithmetic uses 60-digit working precision.
Operands and target results are bounded to 60 coefficient digits, absolute value
at most 1e30 and stored decimal exponent -30 through 30. These are engineering
bounds. Except the explicitly rounded operations, any Inexact/Rounded/Underflow/
Overflow arithmetic signal blocks the claim. A nonterminating `ratio` is therefore blocked; this gate
does not invent a display tolerance or accept an approximate ratio as exact.
The reviewer remains responsible for the formula, compatible units and economic
meaning. Transitive source IDs accompany each derived claim in the receipt.

`basis-points-amount` computes amount × quoted basis points ÷ 10,000. The fixed
divisor is the mathematical definition of a basis point; do not invent a source
record or add a fake reviewed operand for it. The amount, quoted rate, time basis,
currency and economic applicability still require review. The operation performs
no implicit currency rounding and permits no caller-supplied conversion constant.

`percentage-amount` computes amount × quoted percent ÷ 100, with the same exact
arithmetic and source-review requirements. For example, supplied positive gain
975 and quoted percent 18 produce 175.50; interpreting the same 18 as basis points
would produce 1.755. Never choose the rate unit by magnitude or silently convert
between them. The fixed 100 is the definition of percent, not a fabricated source
operand. Negative amounts and rates retain their signs; whether an illustration
should use them requires separate method review. This operation does not infer
tax treatment, loss benefit, period or a zero floor, and performs no rounding.

`mean`, `minimum` and `maximum` require 1–100 distinct reviewed operand pointers.
Repeated values at different pointers are valid; repeated pointers are not implicit
weights. The mean denominator is the actual number of operands, not a policy
minimum, inferred sample size or extra source constant. Mean uses the existing
exact arithmetic guards: a nonterminating mean blocks. Minimum and maximum
inherit **every** compared operand's transitive sources, including values not
selected. A missing or unsupported unselected value still blocks the result.
These operations neither invent a zero floor nor establish benefit eligibility.
For example, a supplied 180000 potential benefit and 165000 cap may support a
minimum of 165000 only after review establishes that the cap applies to the same
modeled event and period. A zero used in a maximum needs its own truthful support;
an unrelated zero or a fabricated source value does not establish a policy floor.

### Explicitly rounded division and population deviation

Some supported methods require finite output from a nonterminating division or
square root. Use a named operation declaring the rounding at that step; do not
weaken `ratio`, insert a tolerance or relabel a computed amount as a quoted fact.

```json
{
  "operation": "rounded-ratio",
  "operands": ["/funding/remaining_amount", "/funding/remaining_months"],
  "unit": "USD/month",
  "places": 2,
  "rounding": "ROUND_CEILING"
}
```

`rounded-ratio` requires exactly two reviewed operands and a nonzero denominator.
It divides their exact finite values and rounds **once** to `places`. A synthetic
remaining amount 58459.53125 over 48 months yields 1217.91 under the shown upward
cent convention. This is a declared modeling convention, not proof that a source
prescribed rounding upward or that a funding recommendation is suitable.

`rounded-population-standard-deviation` uses the same exact five-key shape, with
1–100 **distinct** reviewed observation pointers. It calculates population standard
deviation: square root of the sum of squared deviations divided by the actual
observation count. There is no supplied or invented count operand, sample correction,
annualization, weighting, discarded observation or zero substitution. Equal values
at different pointers remain separate observations; one observation and an all-equal
population produce zero. Sample adequacy, population membership, comparable units
and population versus sample method remain reviewer responsibilities.

Both operations require `places` as an actual integer 0–8 (not boolean/string),
and `rounding` as exactly `ROUND_HALF_UP` or `ROUND_CEILING`:

- HALF_UP rounds nearest, with exact ties away from zero.
- CEILING rounds toward positive infinity: -2.5 at zero places becomes -2,
  while HALF_UP produces -3. An exactly representable value is not incremented.

Already bounded decimal operands become exact rational numbers. Ratio rounding
uses integer division; population variance uses exact rational sums, and square-root
rounding uses integer-square comparisons. There is no rounded intermediate variance,
floating square root or dependence on ambient decimal precision. Existing numeric
bounds still apply to operands and candidate results. Tiny values can round to zero,
or the next positive quantum under CEILING; that does not establish zero variation.

For the synthetic population 800, 1000 and 1200, the exact mean is 1000 and the
deviation rounded HALF_UP to eight places is 163.29931619. A threshold using that
rounded deviation and a supplied multiplier 3 is 1489.89794857. Describe it as
using the rounded deviation, **not** as the unrounded native threshold. A later
`round` acts on an already rounded operand; it cannot recover lost precision and
may differ from rounding the original expression once. Keep this composition
visible in formulas and prose. If exact trigger semantics or a close boundary
matter, obtain a separately justified method rather than silently changing policy.

Formula rendering includes both `places=N` and `rounding=MODE`. A result differing
from the declared operation blocks; there is no tolerance. Source closure, cycle
detection, unknown/local/unsupported operand blocking and detached review bindings
remain unchanged. Specialist review must assess units, time basis, cap applicability,
rounding direction and decision sensitivity. These operations grant no advice,
payment, trade, screening-disposition or professional-approval authority.

### Exact whole months from source dates

```json
{"operation":"whole-months-between","operands":["/inventory_date","/goal_due_date"],"unit":"months"}
```

This operation requires exactly two separately reviewed, real `YYYY-MM-DD` strings:
start then end. The unit is exactly `months`; no rounding or extra options are
allowed. Dates must be ordered, have the same day of month, and span 0–1200 months.
The candidate result must be an actual JSON integer, not a boolean, float or numeric
string. Gregorian years 0001–9999 are supported. Timezones, timestamps, compact dates,
stub periods and month-end substitutions are rejected rather than approximated.

For example, 2026-11-05 to 2028-11-05 gives 24 months and to 2029-11-05 gives 36;
2026-01-31 to 2026-02-28 is not accepted as a whole matching-day period. Both date
sources and their transitive dependencies are retained; missing, unsupported or
cyclic operands block. This establishes only the calendar interval. A reviewer must
confirm which supplied dates govern the model, contribution timing, and whether
annual compounding or monthly payments are appropriate. It does not substitute a
locally chosen working date for the actual supplied inventory/valuation date.

### Formula descriptions bound to reviewed calculations

Free-form formula notes are not local metadata. Migrate each description to a
leaf named `formula`, then use `classification: formula-text` with
`formula_binding: {"claim_id": "/calculation/annual_charge"}`. The referenced claim
must already qualify as `derived`. The field and subject checks must be matched;
factual value bindings and another derivation on the formula field are forbidden.

```python
operation = {
    "operation": "basis-points-amount",
    "operands": ["/input/balance", "/input/annual_bps"],
    "unit": "USD"
}
text = render_formula(candidate, operation, candidate["calculation"]["annual_charge"])
# With reviewed inputs 92000 and 35 and result 322:
# basis-points-amount(92000, 35) = 322 USD
```

This named-operation rendering uses the exact reviewed operands, result and unit;
explicit `round` also displays `places=N`. The candidate formula must exactly
match that representation. All transitive calculation sources are inherited, and
a changed, missing, cyclic or blocked dependency blocks the description. A correct
rendering does not establish that the formula is economically appropriate; the
separate reviewer still checks units, period, applicability and source meaning.

### Composed prose with explicit dependencies

For mixed narrative and calculated values, migrate a leaf named `text` to an
explicit `templated-text` decision:

```json
{
  "claim_id": "/memo/text",
  "classification": "templated-text",
  "verdict": "supported",
  "subject_check": "matched",
  "field_check": "matched",
  "rationale": "Separately reviewed literal wording describes the supplied quote and absent approval; the numeric result is a distinct reviewed calculation.",
  "evidence": [{"source_id": "S1", "field": "content", "start": 0, "end": 14, "quote": "Fee is quoted."}],
  "text_template": {"segments": [
    {"literal": "Quoted annual fee USD "},
    {"claim_id": "/calculation/annual_charge", "format": "decimal-2"},
    {"literal": ". Approval: "},
    {"claim_id": "/input/approval"}
  ]}
}
```

The citation above is a shape example; actual text, spans and rationale must match
the separately supplied packet and actual wording. `render_text(candidate,
text_template)` prepares the exact candidate string. There must be 1–1,000
segments, at least one claim reference, and at most 20,000 rendered characters.
Segments have exactly `literal`, or `claim_id` with optional `format`. There are
no expressions, substitutions, external lookups or automatic value discovery.

Every referenced leaf must qualify separately; missing, cyclic or unreviewed
dependencies block. `plain` (the default) preserves strings, displays finite
numbers, spells booleans `true`/`false`, and renders an explicitly reviewed null
as `unknown`. Containers, including empty containers, cannot be interpolated.
`decimal-2` accepts an exact cent value only; use a separately reviewed `round`
claim before displaying a non-cent calculation. It never silently rounds a
financial assertion. The candidate must exactly equal the rendered text.

**Literal text remains a semantic judgment, not computed evidence.** Any nonempty
literal segment requires exact source citations on that decision, matched subject
and field checks, and an explicit supported reviewer verdict/rationale. Citations
alone do not establish the wording's truth. A false approval, delivery claim,
invented amount or client preference in a literal must be rejected by the separate
reviewer. This component deliberately does not pretend to identify such claims
with a word filter; a regression demonstrates that a dishonest supported judgment
can still pass exact-rendering checks. Do not report that test as automatic
detection of unsupported prose.

All referenced sources and literal-review citations are unioned into the receipt,
including context sources on unknown, local and packet declarations. The receipt
labels the assurance `exact-rendering-plus-recorded-literal-review-only`.
Templated text cannot populate a scalar authority, financial, client-identity,
permission or origin field: the target must be named `text`. Neither formulas nor
templated text nor local references can serve as financial arithmetic operands.
They grant no approval, identity authentication, access permission or delivery
clearance. Audience and actual-draft review still apply to the final bytes.

P7 migrations retain the original artifacts separately. They must map each old
blocked field to its explicit replacement/declarations, preserve already supported
facts and genuine origin IDs, and bind new field inventories, reviews and content
plans. Mixed preparation prose must accurately distinguish any subsequently
performed model review from still-pending human professional review; do not carry
forward an obsolete “no review occurred” claim after a new review takes place.

### Calculations held in separate artifacts

Combine the unchanged JSON objects into one candidate before inventory and review:

```python
candidate = bundle_artifacts({
    "trade-input": {"gross": "9650.00", "fee": "24.75", "currency": None},
    "calculation": {"net": "9625.25"}
})
```

These illustrative numbers still need detached source support. The helper accepts
1–1,000 nonempty JSON objects, preserves their exact mapping keys and values, and
creates only `{"artifacts": ...}`. Keys are **local addresses**, not established
upstream artifact IDs or evidence of original file identity. JSON serialization
does not preserve source file whitespace; retain and bind original bytes separately.
All leaves, nulls and empty containers remain subject to inventory and review.

The net claim `/artifacts/calculation/net` can use the existing `difference`
operation with operands `/artifacts/trade-input/gross` and
`/artifacts/trade-input/fee`. It inherits both operands' source dependencies.
Missing or unsupported operands block the derived claim; local/packet metadata,
unbound constants and values from an external receipt cannot stand in for operands.
Existing exact Decimal and explicit rounding rules still apply. No exchange rate,
currency, return assumption or external calculator claim is inferred.

Content plans must reference these exact reviewed **leaf** pointers. A pointer
such as `/outputs/net` does not resolve just because another file has that key.
Whole-container pointers require a separate explicit expansion into reviewed leaves;
this evidence gate does not silently interpret them. The full projected bundle is
a review envelope, not necessarily a native package input schema. Select a retained
artifact explicitly for native validation, preserving the complete review bindings.

Receipt status is `reviewed-for-draft` only if bindings, complete inventory and
every field decision qualify. It retains `claim_reviews` (claim_id, classification,
status, source_ids, findings), safe `reviewed_fields`, `withheld_claim_ids`, reviewer
declarations, limitations and a full content digest. `projected_input` equals the
unchanged candidate only when all fields qualify; otherwise it is null. Partial
reviewed fields are diagnostic evidence, not a schema-valid executable input.
Do not drop array entries or fabricate nulls to force a native schema to pass.
Amend the candidate from raw evidence and obtain a newly bound review instead.

Release composition must reconstruct the receipt from its detached originals,
require overall `reviewed-for-draft`, resolve every block claim ID to a reviewed
row, and include **all** its transitive source IDs in the block's source dependencies.
Missingness statements and labels still require audience assessment in context.

## Executable worked example

`example()` returns `(candidate, packet, inventory, review)` for a small **synthetic**
account with a supplied value and unknown tax treatment. It is for local integration
tests and schema learning; it is not a factory for real reviewer approvals.

```python
import evidence_gate
candidate, packet, inventory, review = evidence_gate.example()
receipt = evidence_gate.check(candidate, packet, inventory, review)
assert receipt["status"] == "reviewed-for-draft"
assert receipt["projected_input"]["tax_treatment"] is None
assert not receipt["identity_authenticated"]
```

Tests: `python3 -B tools/test_wealth_p5_evidence.py` and
`python3 -B tools/test_wealth_p6_evidence.py` from the repository root. The P6 cases
exercise fresh synthetic examples and compatibility; they do not reclassify P5
diagnostic cases as held-out model evaluations or establish professional acceptance.
The P7 representation tests are in `tools/test_wealth_p7_evidence.py`; the bounded
rounding, percentage, aggregate and date-interval tests are in
`tools/test_wealth_p9_evidence.py`. Run with `PYTHONDONTWRITEBYTECODE=1` to preserve
frozen source inventories. These are software regressions, not professional review.
