# Utilization review evidence packet — draft

Adapt these sections to the requested format. Use clear headings and descriptive
source-link labels; a labeled list can replace a wide table. Report the current
evidence state, rather than describing what a future packet will contain. With no
raw records, provide a compact gap review: mark the context as not supplied, state
that there are no supplied source or criterion records to review, and identify the
missing clock dependencies and owner questions. Do not manufacture rows or identities.

## Case and service context

- Case/request identity, payer owner, reviewer capacity and review as_of: supplied
  values with locators, or explicitly not supplied.
- Actual market, program, product, jurisdiction and profile applicability: supplied
  evidence or specific unresolved fields.
- Requested service, member token, provider, service date, receipt and supplied
  urgency: preserve source values and identify each missing or incompatible dependency.

## Sources and criterion evidence

List supplied source IDs, versions and locators, plus actual completeness assertions.
An unavailable inventory is unknown, not confirmed empty. When no raw records were
provided, state that limitation here; a prompt's description is not an inspected record.

For supplied criteria, retain the following relationships in a table or labeled entries:

| Criterion / kind / version | Service-date applicability | Observation IDs | Supplied or arithmetic evidence state | Contrary evidence / unknowns |
| --- | --- | --- | --- | --- |

Record every supplied observation and exact unit/threshold basis; do not infer
medical necessity, benefit decision or diagnosis. State those decisions as not
determined by this package. Preserve attributed observations even when missing
request scope prevents a combined evidence state.

## Administrative clock

- Supplied rule, scope, start event, receipt and assessment time; identify missing
  or incompatible dependencies and unsupported clock features.
- UTC target and remaining seconds: retain actual native results if independently
  supported; otherwise state not determined and the reason. Missing clinical evidence
  alone does not invalidate a separately supported clock. No default deadline applies.

## Questions for accountable owners

Give each open question its missing evidence, affected result and owner role. Use
actual owners when supplied; otherwise identify the role to confirm, without assigning
an invented person. For example, intake/source ownership can resolve case context and
record completeness; the qualified clinical reviewer can resolve criterion applicability
and conflicting observations; the applicable rule owner can supply the clock basis.
Ask only questions that address actual gaps in this packet.

## Decisions, artifacts and handoff status

- Qualified reviewer decisions still required; clinical appropriateness, medical
  necessity and benefit decision remain not determined by this package.
- Native artifact and actual input/output validation status. If required native
  inputs were absent, identify this as a narrative gap review with native processing
  not run. Do not present an incomplete narrative as validated native JSON.
- Inherited issues, any reviewed context mapping and proposed receiver. A proposed
  handoff is not a completed receiver validation or transmission.
- Source authenticity, professional acceptance and external action status; retain
  unverified or unperformed states rather than implying approval.
