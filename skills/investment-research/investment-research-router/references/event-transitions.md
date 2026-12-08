# Fixed offline event transitions

Use `scripts/review_event_transition.py REQUEST.json --library-root LIBRARY_ROOT`
for one supplied corporate event and the fixed sequence: event mechanics → issuer
credit → issuer surveillance → investment thesis. This is separate from the routing
plan. It executes installed local native validators and calculators, and returns
candidate versions plus a proposed ledger. It never writes live records or approves
research. Save the request separately; reconstruct a result with
`OUTPUT.json --input REQUEST.json --library-root LIBRARY_ROOT`.

Read the paired synthetic inputs in `evals/files/event-transition-announced.json`,
`event-transition-completed.json` and `event-transition-completed-dcf.json` before
forming a request. They contain complete native artifacts, not production evidence.
`--check-request` checks only envelope/version/ledger structure and reports that
native execution was not performed. The full library and all dependencies are
required for actual execution. A standalone router cannot impersonate missing
methods. The executing module must belong to the verified router installation.

## Request and immutable versions

The exact top-level fields are `schema_version: ir-event-transition/1.1`,
`workflow_version: 0.5.0`, `transition_id`, `execution_state: ready`, `event`,
`credit`, `surveillance`, `thesis`, `associations`, `processed_events`,
`observed_ledger_hash`, `event_revision`, `prior_transition` and `model_updates` (an empty list when unused).
Extra fields, arbitrary commands/graphs and interrupted states reject.

`event` contains `package_version`, `manifest_hash`, `input`, `output` for the
actual corporate-event method. Each receiving stage contains `package_version`,
`manifest_hash`, `artifact_id`, `base_version`, `candidate_version`,
`observed_current: {version, input_hash, output_hash}`, `prior_input`,
`prior_output`, `candidate_input`, `candidate_output`. Native package versions are
checked against installed metadata; manifest hashes are canonical JSON hashes of
the actual package manifest. Artifact version labels are supplied assertions;
observed-current hashes/version must match the separately retained prior artifacts.
Candidate version must differ and artifact IDs must be unique. Both old and
candidate native outputs are validated and recomputed. Prior artifacts remain
unchanged. Changed source records require new IDs; an old source version cannot be
rewritten in place. Nothing authenticates a model store or locks its live version.

All candidates have exactly the event's issuer/security identity, current research
as-of, knowledge cutoff, use date, purpose, audience and information barrier. Prior
contexts cannot regress or change date precision, identity, audience or purpose.
Native permission, expiry and source-availability controls still apply to both old
and new contexts. Source ID/version collisions reject. Event sources/citations and
all prior sources survive; each stage must explicitly carry unresolved issues from
the prior artifact and preceding stages. Package inventories are checked before
and after execution. A failure releases no candidate result or new ledger.

## Reviewed event associations and financial scope

`associations` has exact fields `event_id`, `credit_risk_id`,
`thesis_catalyst_id`, `thesis_variant_id`, `thesis_falsifier_id`,
`review: {reviewer_id, reviewed_at, evidence_refs}` and `observed_stock_bindings`.
Review must be dated after event knowledge and no later than the research cutoff
and as-of day. Review identity and its evidence are supplied, not authenticated.
IDs identify exact credit risk, surveillance trigger and thesis records;
merely grouping arbitrary artifacts does not establish a transition.

Each stock binding has `state` (`before` or `after`), `field` (`cash` or `debt`),
`period_end`, `source_id`, `source_version`, `locator`. Require exactly both before
cash/debt bindings, plus both after bindings for completed events. The selected
financial-statement source version and precise registered block must match native
financial evidence; source knowledge cannot precede the reported balance. Credit
cash/debt must equal the corresponding event bridge stock and declared dates.
Money scale is exact (`USD_m` and USD/millions, for example); no FX/scale conversion
occurs. Currency, accounting basis, consolidation and fiscal calendar must match.
The source assertions still require independent source-text and economic review.

For proposed/announced events, reported credit and surveillance financials remain
verbatim. The new credit risk and surveillance `operating-risk` entry preserve the
exact event ID, status, effect basis and bridge changes as a **conditional review
trigger**. The thesis appends a pending catalyst and conditional net-debt variant;
consensus is explicitly unknown, and falsifier observations remain unchanged.
No pro forma number can be promoted into a reported observation by relabeling it.

For a supplied completed event, after-stock date must equal its effective date.
New native credit inputs must independently reconcile debt inventory, adjustments
and observed financials. Credit's reconciled reported net leverage must be available
and equal native surveillance's current net leverage; an unavailable credit
measure cannot be laundered through standalone surveillance calculation. Native
surveillance enforces reported dates and comparable period lengths; its prior
financials must match the retained credit version. This supports only the explicit
same-scope event bridge; intervening flows or consolidation changes that prevent
stock reconciliation require separate analysis.

The existing thesis falsifier identified by `thesis_falsifier_id` must already test
`net_leverage_x`, with ratio units, same currency/accounting/consolidation basis.
The candidate preserves its threshold/operator, changes only the observed metric,
observation date/period and evidence to actual native surveillance values, and adds
an occurred catalyst. The native thesis method then determines whether its supplied
invalidation criterion is triggered. Narrative thesis text and unrelated forecast
expectations are immutable in this transition. Broader analyst revisions require a
separate reviewed native input, not an arbitrary workflow patch.

## Optional completed-event DCF stock update

`model_updates` may hold one DCF update. Its exact fields are `event_id`, `proposal`
(the native preparer's version/manifest/input/output), `package_version` and
`manifest_hash` for the DCF receiver, `prior_model_output`, `receiver_input`,
`receiver_output`, and `stock_scope_review: {cash_scope_equal, debt_scope_equal,
balance_date, evidence_refs}`. Explicit reviewed equality of cash/debt definitions
must be true, with current effective balance date and cited evidence. The DCF
valuation security, share class and share-count basis must match the event.

The entire prior model is actually calculated and its saved output validated.
Use the existing financial-model-update-preparer; its observed-current version/hash
checks and scalar patch ledger remain mandatory. Patches must exactly cover changed
cash, debt and share stock fields: `/bridge/cash_and_equivalents`,
`/bridge/total_debt`, `/diluted_shares`. Previous values must equal the event
baseline and candidate values must equal the reconciled completed-event stocks.
The existing `model-update-to-dcf` adapter validates and computes the exact staged
candidate; the separately supplied receiver output must match. Forecast rows,
discount rates and operating assumptions cannot be inferred from an event bridge.

Operating-model revisions continue through the existing native update-preparer and
three-statement adapter with separately prepared annual statements. A single-event
cash/debt/share bridge does not establish a complete new annual income statement,
balance sheet or cash-flow statement; that projection is intentionally unsupported
by this event transition.

## Ledger, interruptions and output

`event_revision` is integer 1 for an initial event and integer 2 for the only
supported follow-on: a proposed/announced event advancing to supplied completed
status. `prior_transition` is null initially. A completion after a pending review
must provide `{input, output}` for the exact previous initial transition. Its full
output is reconstructed using the actual native packages through a bounded,
nonrecursive initial-transition executor. Nested prior transitions reject. Earlier
package versions require separate retained-version migration; a changed current
package cannot silently revalidate a different historical implementation.

`processed_events` is a bounded ordered list (up to 1,000) of records containing
`event_id`, `transition_id`, `request_hash`, `previous_ledger_hash`, `state`,
`event_status`, `event_revision`, `event_type`, `event_input_hash`,
`event_output_hash` and `candidate_versions`. The latter binds each of credit,
surveillance and thesis to `{artifact_id, version, input_hash, output_hash}`.
Each state is `candidate-produced`; each previous-ledger hash equals the canonical
hash of the complete preceding list. Transition IDs must be unique. Each economic
event ID may appear initially once and then once more only as revision 2 completed.
Same/lower status, repeated completion, skipped revisions, cycles and a duplicate
transition ID reject before any native computation. A new completed event can
still start at revision 1 when there is no prior pending record.

`observed_ledger_hash` must match the supplied list. For a lifecycle completion,
the complete ledger must equal the actual previous output ledger, whose latest
entry is the pending event. Every receiving stage's prior input/output/base version
must equal the exact candidate produced by that pending transition and the ledger's
hash bindings. Unrelated historical grouping or self-reported current version
labels cannot replace reconstruction. Event identity/type, terms, effective date,
baseline and financial/valuation scope remain fixed; cancellations, amendments and
other lifecycle transitions require separate analysis. Completion sources may use
new IDs/versions, preserving every previous source record and context.

For this lifecycle completion, replace only that event's associated active credit
risk, surveillance trigger and thesis catalyst with completed evidence; do not append
a second active pending/occurred pair. Remove only its bound conditional thesis
variant, and update the existing source-bound falsifier from observed surveillance.
The prior artifacts remain immutable, retained separately and hash-bound in both
ledger entries. All inherited issues remain visible, including a formerly missing
consensus observation; this transition does not silently resolve historical review
issues or establish source truth.

This is a supplied-history guard, not a durable exactly-once service: a caller must
retain the result and resolve live concurrency in its own storage. A fully supplied
history is not authentication of an institution's actual ledger.

On success, `ir-event-transition-result/1.1` contains candidate versions, preserved
prior input/output hashes, actual native outputs and their original inputs, reviewed
associations, optional native DCF handoff, inherited issues and one appended ledger
record bound to the whole request. The status is always `candidate-review-required`.
No approval, publication, trading, source authentication or live-record change is
created. An exception, timeout, malformed JSON, manifest drift, stale version or
interruption emits a controlled error, not a partial success ledger. Retry from the
retained request and current independently observed versions; no automatic resume.
