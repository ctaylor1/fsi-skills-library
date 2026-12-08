---
name: investment-research-router
description: >-
  Route declared investment-research jobs to bounded native methods, shared owners or explicit capability gaps using a supplied installation inventory. Choose research workflows, review dependencies, or run the separately invoked offline event-to-credit, surveillance and thesis transition with retained native artifacts. Route planning itself launches no skills.
license: MIT
compatibility: Offline Python 3.10+ with supplied JSON. Optional enterprise services are separately provisioned; no credentials, licensed data or live connectors are bundled.
metadata:
  aws-fsi-category: "Investment Research"
  aws-fsi-skill-type: "Workflow or orchestration skills"
  aws-fsi-risk-tier: "R2"
  aws-fsi-archetype: "Domain workflow"
  aws-fsi-agent-pattern: "Interactive decision-support copilot"
  aws-fsi-delivery-wave: "Wave 2 - analytical production"
  aws-fsi-action-mode: "Draft-only; no system-of-record change"
  aws-fsi-scheduled-agent: "no"
  aws-fsi-baseline-status: "existing-updated"
  aws-fsi-human-approval: "external-delivery"
  aws-fsi-data-classification: "Confidential"
  aws-fsi-jurisdictions: "Deployment-specific applicability review required"
  aws-fsi-owner: "Investment Research"
  aws-fsi-primary-user: "Research analyst"
  aws-fsi-version: "0.5.0"
  aws-fsi-recertification-date: "2027-11-05"
---

# Investment Research Router

Use this skill when the research job needs a method/owner selected. Translate the
user's request into explicit intents in [references/routes.json](references/routes.json).
If subject, job or required method profile is unclear, preserve that uncertainty and
clarify it before recommending an analytical method. The local script handles
declared intents; it does not perform general natural-language intent recognition.
Use each capability's exact `required_profile.field` and allowed values. These
selectors describe the requested method; they do not populate or validate its
native input, including profiles nested inside retained models.

The 42-capability roadmap in [references/capabilities.json](references/capabilities.json)
distinguishes bounded installed methods from planned methods. Each installed
capability records its exact native `package_version`; repository validation checks
these versions against installed skill metadata and this bundled registry. This
registry describes the local release, not the version installed in another environment.
Supply an installation
inventory to distinguish missing packages from unknown deployment state. Inventory
entries are provider-qualified; similarly named external plugins are not assumed
interchangeable. Read [references/handoffs.md](references/handoffs.md) before composition.

1. Read [references/schema.md](references/schema.md) and the paired synthetic
   [evals/files/input.json](evals/files/input.json). Collect actual identity, purpose,
   audience and dates. Unknown evidence is a gap; do not manufacture missing facts.
2. Run `python3 -B scripts/validate_input.py INPUT.json`. Resolve structural errors
   before computing. Record semantic gaps; a partial result can be useful.
3. Run `python3 -B scripts/calculate_or_transform.py INPUT.json` and retain the JSON
   as an internal draft. Review each route's status, profile limits, dependencies and native-only handoff flag.
4. Run `python3 -B scripts/validate_output.py OUTPUT.json --input INPUT.json`.
   The complete retained input is mandatory. Missing/extra/tampered output fails.
5. Give the reviewer the draft and unresolved issues. This plan launches no package; use producer and consumer native validators before an actual handoff.

Read [references/evidence-standard.md](references/evidence-standard.md),
[references/controls.md](references/controls.md) and
[references/domain-rules.md](references/domain-rules.md) for boundaries. Analytical
views belong to the selected research method; client suitability, transaction work,
publication clearance, legal conclusions and execution retain their separate owners.

No external delivery, approval, trading or system-of-record change is performed.
Successful reconstruction establishes consistency with supplied input only.
Professional acceptance and deployment authorization remain not established.

## Reviewed composition

Incoming reviewed adapter plans are listed with their installed dependency status. Read
[adapter registry](references/adapters.json). Use
`python3 -B scripts/review_handoff.py REQUEST.json --library-root LIBRARY_ROOT`
(the library also exposes `tools/review_ir_handoff.py`) only with installed producer/receiver packages
and retained producer original/output plus the proposed receiver input. It validates
both native contracts and computes a source-bound receiver artifact. Validate a saved
handoff using `OUTPUT.json --input REQUEST.json`. This separate library tool does not
ship or launch missing dependencies; routes alone establish no adapter compatibility.

Mapped receiver fields must be empty or exactly equal to the proposed projection.
Conflicting forecasts, maturities, covenant tests or review findings require human
adjudication; adapters never silently discard them. All sources remain supplied and
unverified. The installed full-library path is an explicit offline dependency for
reviewed composition; standalone route planning does not require it.

Phase 3 adds exact staged-model handoffs to the corporate three-statement and DCF
engines, and single-event bridge review by the research quality reviewer. A model
receiver must equal the proposed candidate; the original version and hash remain
bound to the preparation artifact. Event QA requires explicit numeric, risk and
disclosure coverage and retains conditional forecasts and human review findings.
Neither preparing a candidate nor checking its arithmetic approves a model,
establishes event completion, clears publication or changes a live workbook.

Phase 4 completes the 42 target packages with bounded macroeconomic, cross-asset
theme, sovereign, public-finance and structured-credit research. Check each native
method's supported geography, accounting/security scope and model profile. Complete
package inventory does not imply every market, instrument or waterfall is supported.
The macro-observations-to-theme handoff requires an explicit observation ID subset
and the same economy context; it transfers vintage evidence without creating a
shock, causal coefficient, forecast probability or portfolio instruction.

## Event-driven version transitions

For a supplied corporate event that must flow into credit research, surveillance
and a thesis version, read [event transitions](references/event-transitions.md).
Invoke `python3 -B scripts/review_event_transition.py REQUEST.json --library-root LIBRARY_ROOT`
only with the fixed workflow's separately retained native inputs and outputs,
installed version/manifest pins, previous versions, reviewed associations and
processed-event ledger. This explicit invocation executes local native checks and
calculations; ordinary routing retains its planning-only behavior.

Pending events create conditional review triggers and thesis scenarios. They never
replace reported credit balances, surveillance observations or thesis falsifier
observations. Completed events require separately supplied observed stock evidence
and exact financial-basis reconciliation before a candidate version is produced.
Optional DCF stock updates reuse the existing model-update preparer and reviewed
native DCF adapter. Operating model revisions require separately prepared native
statements; a single-event bridge does not establish annual historicals. No forecast
mechanics, live storage lock, persistence or approval
is inferred. Exact replay and status regressions reject before native execution.
A pending event may advance once to completed only with the exact prior transition
and candidate-version bindings; prior artifacts remain immutable. Interrupted runs
release neither candidate records nor an advanced ledger. Reconstruct a saved
result with `OUTPUT.json --input REQUEST.json --library-root LIBRARY_ROOT`.
