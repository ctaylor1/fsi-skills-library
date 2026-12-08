# Source-bound market surveillance mode

Choose mode=source_bound with object_type=market_surveillance_case_review. The top-level
foundation object adds only this explicit mode; other unknown keys/modes reject.
Data contains profile, scope, orders, trades, messages, hypotheses, market_context
and criteria. Each material field is an exact value/source_refs/fact_ids claim;
row lists also have distinct native record_id. Explicit null is valid partial input.
Read [controls](phase4-controls.md) and [input schema](phase4-input-schema.md).

The episode must lie in the supplied timezone-aware venue session. Escalation must be
source-bound and received by cutoff. Every order/trade/message account, instrument,
venue, session, period and quantity unit must agree with the actual episode. The exact
expected event population and stream completeness are explicit. Duplicate documentary
records of one event count once; conflicting event identities withhold dependent rates.

Order lifecycles require one opening/new event, consistent sequence/time precedence,
no unsupported post-cancellation events and fixed side. Trades must link to in-period
orders and not precede their opening; ambiguous multiple event representations of one
trade ID withhold comparison. Linked messages and hypothesis support/counterevidence
must refer to actual episode records. Supplied interpretations are not inferred intent.

A cancellation rate uses unique eligible created orders and orders ending in cancel,
not cancel-message count or quantities. Execution quantity totals deduplicate trade
identities and retain quantity units. Market-volume participation requires an exactly
matched instrument/venue/session/period/unit and complete positive denominator;
values above its volume are inconsistent. Criteria use the profile's exact method
and version, a plain-decimal proportion and explicit >= direction. The threshold
comparison uses exact fractions and is not a manipulation or exoneration decision.

The specialist profile has exactly sixteen claim fields: profile_id, version, sector,
activity, jurisdictions (distinct list), legal_entity_id, effective_from, effective_to,
reviewed_on, review_owner, authority_scope, method_ref, method_version, adopted,
applicability_reviewed and conflicts_resolved. Each is an exact value/source_refs/fact_ids
object. Context sector/activity and home legal entity/jurisdiction must match; every
actual affected jurisdiction needs coverage. Dates and source provenance must support
the assessment and cutoff. All three supplied review flags must be true before dependent
comparisons. This checks supplied consistency, not legal applicability, actual adoption,
reviewer appointment, authentic source truth or professional acceptance.

## Native output and ownership

Outputs retain observations, documentary conflicts, UTC chronology, counts, withheld
rates/criteria, source-bound hypotheses and alternative explanations. No legacy default
score or close recommendation is emitted by this mode. Validate with --input pointing
to the separately retained original; alterations, extra fields, action flags and
wrong originals fail detached reconstruction. Capital Markets owns surveillance;
triage, adjudication, communications supervision, CFC case QA and any STOR/SAR reporting
retain their distinct mandates. Adjacent handoffs need a separately reviewed native
mapping; no automatic filing, cross-audience disclosure or schema conversion is bundled.

Primary source scope and update limits are in [source review](phase4-source-map.md).

## Exact activity, identity and joined quantities

The documented native activity is escalated-market-surveillance. A mutually matching
profile/context label for an unrelated activity is rejected. Supported equivalent
source timestamps normalize to the same instant only for event identity/lifecycle
comparison; the raw facts and timestamp strings remain in retained observations.

Within this bounded contract, new/amend quantity is total current order quantity and
trade quantity is fill quantity, in the exact declared quantity unit. Cancel quantity
is a retained source observation and never additional submitted volume. Different venue
quantity semantics require a separately reviewed adapter. Every joined fill must have
the order's side, occur after its opening and before cancellation, and cumulative fills
must not exceed the total quantity effective at that point. An amendment below prior
fills is inconsistent. Cancellation at the exact execution timestamp is unresolved
without finer precedence and withholds the joined measures. These gaps retain known
raw observations/counts while withholding affected aggregate quantity and comparisons;
no contradictory fill is silently corrected, netted or treated as market-abuse proof.

Supported amount/quantity/price strings normalize to exact rational numeric identity
only in semantic duplicate fingerprints. Thus50.10/50.100 or25/25.0 represent the same
economic quantity. Original source claims, raw fact values and observations remain
unchanged, and every claim still requires an exact typed Foundation fact match. IDs,
currencies, contracts and arbitrary strings are never normalized.
