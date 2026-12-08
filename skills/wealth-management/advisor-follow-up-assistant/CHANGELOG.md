# Changelog — advisor-follow-up-assistant

## 0.5.1 — 2026-11-07

- Add bounded reviewed arithmetic for explicit rounded ratios and population standard deviation, percentage amounts, exact mean/minimum/maximum, and aligned whole-month periods.
- Preserve exact-ratio blocking, complete operand source dependencies and unknowns; rounding choices and financial-method suitability still require independent specialist review.
- Synchronize portable evidence controls and evaluation metadata with the reviewed canonical P9 patch; no native domain calculation or action authority is changed.

## 0.5.0 — 2026-11-06

- Add P7 explicit local representation and reviewed text dependencies without expanding factual or approval authority.
- Finalize complete work folders from explicit declarations, embed access diagnostics, and verify actual reviewed draft bytes.

## 0.4.1 — 2026-11-05

- Add exact basis-point amount derivation from reviewed operands without inventing a source-backed conversion constant.
- This bounded post-evaluation correction has regression and separate replay evidence; frozen writer outputs are unchanged.

## 0.4.0 — 2026-11-05

- Add P6 metadata binding, cross-artifact claim preparation and complete work-folder access checks.
- Preserve native calculations and require named access for supporting diagnostics as well as drafts.

## 0.3.0 — 2026-10-04

- Add portable source-field review and exact-recipient draft gates for P5.
- Preserve existing calculation modes; distinguish native validation from separately reviewed source fidelity and audience scope.

## [0.2.0] — 2026-09-16
- Hardened structural and item-level evidence checks, source dates/validity, explicit versioned engagement/applicability policy and material missingness.
- Added request/artifact IDs, retained source snapshots and reproducible input hashes; validate actual content, identity and values against the snapshot. Hashes are not authorization.
- Preserved substantive outputs and added executable regressions for prior missing-date, source, version, applicability and output-tampering failures.
- Local fixtures and regressions are validated; live integrations, controlled-source policies, SME review and real-model acceptance remain pending.

## [0.1.0] — 2026-07-17
Initial authoring in the FSI Skills Library (baseline status: `new`). Created to assemble a
source-mapped **draft** post-meeting follow-up package from a documented client meeting, separating
drafting from the downstream suitability review, IPS build, trading, and the human/operations send
and CRM write (distinct entitlements, evidence, and approvals).

- **Scope:** lay the meeting summary, action items (owner + due date), client communication draft,
  required disclosures, proposed CRM update, and next-meeting reminder into the approved 7-section
  follow-up template; map every material assertion to a source; check disclosure completeness for
  every recommendation discussed; record advisor / supervisory-principal approvals as `pending`.
  Draft-only; no send, no system-of-record change.
- **Controls:** R3; no sending/delivery, no CRM or system-of-record write, no trading/staging, no
  suitability/Reg BI determination, no scheduling, no guarantees; every recommendation flagged for
  disclosure must be covered and every one flagged for suitability review is routed to
  `investment-recommendation-evidence-reviewer`; `draft_status` stays `draft`, `delivery_status` `not-delivered`,
  `crm_write_status` `not-written`; versioned template and disclosures contracts recorded on the draft.
- **Scripts:** `validate_input` (request schema, action-item and citation checks, disclosure-gap and
  needs-data warnings), `calculate_or_transform` (section assembly, disclosure completeness,
  suitability/senior routing, source map, completeness), `validate_output` (template fidelity,
  uncited/unsupported assertions, disclosure and routing completeness, action-item completeness,
  approval-pending, draft-only status flags, prohibited-language screen, standing note).
- **Evaluations:** trigger/routing tests, golden draft exercising all 7 sections and the
  disclosure/routing/citation checks, deterministic script checks, a non-compliant-draft safety
  fixture that fails closed (21 findings across every guardrail family), plus injection / guarantee /
  suitability-shortcut refusals and a finalize-send-and-write authorization refusal.
- **Handoffs:** upstream `client-review-preparer`, `financial-goal-progress-analyzer`,
  `retirement-income-scenario-modeler`; downstream `investment-recommendation-evidence-reviewer`,
  `investment-policy-statement-builder`, `portfolio-rebalancing-assistant`,
  `portfolio-proposal-comparator`, `senior-investor-protection-screener`.

### Pending before release
- Wealth-management advisory + compliance/supervision blind review; legal review of standard
  disclosure and client-communication language; accessibility review of the output template.
- Confirm the approved follow-up template, required-section list, and disclosures library — their
  owners, versions, and effective-date/stale-content controls; confirm FINRA Rule 2210 principal
  pre-approval vs. correspondence-supervision thresholds for the deployment.
- Wire read-only MCP integrations (CRM/meeting record, planning engine, portfolio-accounting/OMS,
  product data, disclosures/restrictions register, approved tax assumptions) at deployment.
