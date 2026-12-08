---
name: investment-asset-servicing-reviewer
description: "Reconcile supplied cash-dividend and stock-split entitlements against dated receipts, preserving fractional units, withholding assumptions and missing receipts. Use for asset-servicing exceptions; no election, custody instruction or payment execution."
license: MIT
compatibility: "Python3.10+ standard library; offline supplied JSON only. Live enterprise sources, licensed data, approved system-of-record engines and deployment access are separate prerequisites."
metadata:
  aws-fsi-category: "Asset Management"
  aws-fsi-skill-type: "Analysis and evaluation skills"
  aws-fsi-risk-tier: "R3"
  aws-fsi-archetype: "Reconcile & validate"
  aws-fsi-agent-pattern: "Interactive decision-support copilot"
  aws-fsi-delivery-wave: "Phase 2 - AM foundations"
  aws-fsi-action-mode: "Draft-only; no system-of-record change"
  aws-fsi-scheduled-agent: "no"
  aws-fsi-baseline-status: "new"
  aws-fsi-human-approval: "required"
  aws-fsi-data-classification: "Confidential investment context; internal review"
  aws-fsi-jurisdictions: "Supplied vehicle/jurisdiction context; no automatic legal applicability pack"
  aws-fsi-owner: "Asset Management performance and fund operations"
  aws-fsi-primary-user: "Investment operations / corporate-actions analyst"
  aws-fsi-version: "0.1.1"
  aws-fsi-recertification-date: "2027-09-21"
---

# Investment asset-servicing entitlement review

Reconcile supplied cash-dividend and stock-split entitlements against dated receipts, preserving fractional units, withholding assumptions and missing receipts. Use for asset-servicing exceptions; no election, custody instruction or payment execution.

## Supported methods

- `entitlements`: Cash dividend gross=eligible quantity times cash/share; deduct supplied withholding rate. Split total units=eligible quantity times new/old ratio; additional units=post-split minus original. Compare supplied receipt to expected entitlement, using explicit tolerance and payable date.

## Workflow

1. Triage the actual job, object, measurement period, currency, vehicle and accountable practitioner. Read [schema](references/schema.md) before collecting data. This package is development software awaiting institutional acceptance.
2. For investigation, reconcile the supplied source records and version/economic/known-at dates using [source map](references/source-map.md). Preserve unknowns and upstream issues. Do not construct missing facts to make an input validate.
3. Apply [domain rules](references/domain-rules.md). Run `python3 -B scripts/validate_input.py INPUT.json`, then `python3 -B scripts/calculate_or_transform.py INPUT.json`. The native scripts consume supplied JSON; they do not connect to enterprise systems.
4. Validate with `python3 -B scripts/validate_output.py OUTPUT.json --input INPUT.json`. Retain the detached original in approved storage. Validation binds the full input and configuration; it does not authenticate evidence, approve methodology or grant action authority.
5. Review calculations, unavailable measures and exceptions with the responsible professional under [controls](references/controls.md). Use the separate [output template](assets/output-template.md) for narrative; do not add it to native JSON. Route unresolved specialist jobs using [handoffs](references/handoffs.md), retaining the source-bound result and original-input reference.
6. Re-run after any source/rule/version/cutoff change. Return to triage if the request exceeds the documented method. A successful calculation is a workpaper, not completion of the downstream workflow.

## Boundaries and validation

The supplied eligible record-date position is essential. No inference from unsettled trades/ex-dates, stock-loan claims, beneficial ownership, currency conversion or treaty tax. Fractions remain entitlement evidence; cash-in-lieu unsupported.

The [eval manifest](evals/evals.json) includes executable native goldens/negative cases and declarative trigger, routing, source and authority evaluations. Independent domain regressions supplement reconstruction checks. Natural-language evaluation, actual source authentication, domain SME/control review, accessibility, legal/model review where applicable and deployment acceptance remain separate gates. No posting, trading, payment, investor acceptance, external delivery or system-of-record change occurs.

## Routing precision

For a request outside the supported supplied-input modes, explicitly name `asset-management-router` as the triage destination and identify any known receiving specialist separately. This preserves the existing return-to-triage contract. Human operating, accounting and investment authorities retain their decisions and actions; a route grants none. A receiving workflow requires a separate reviewed mapping into its native input contract and independent validation. State proposed routes and unresolved requirements without claiming a launch or completed handoff.
