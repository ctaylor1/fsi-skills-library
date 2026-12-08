# Changelog — portfolio-rebalancing-assistant

## [0.3.0] — 2026-11-08
- Add a complete proposed lot bridge: supplied before/sold/remaining quantities, conserved unadjusted
  basis, quoted values, signed gains/losses and distinct trade-linked modeled buy records.
- Keep fees at trade level and expose linked net results; do not infer new custody lot IDs, legal
  purchase basis, fee tax treatment or execution. Explicit non-proposed lifecycle values reject.
- Preserve partial observations and nullable complete totals. Repair economic source dependencies,
  including prior cumulative basis allocations, and reconstruct all new output fields.
- Add released-case, fractional, missing-evidence, conservation, source and tamper regressions.

## [0.2.0] — 2026-09-16
- Rebuilt as a source-bound wealth-p0-v1 investment workflow in Wave 7 - wealth management P1.
- Explicit domain schema, economic reconstruction, unknown-data coverage, full intent hashes,
  human-review-only posture and expected-value/edge/tamper regression cases.
- Replaced the v0.1 contract; legacy packets require source-backed migration, not default-field insertion.
- Removed execution, approval-token authentication and guaranteed rollback claims; R4 retained in draft-only mode.

- Added mandatory cited upstream issue records and explicit handoff mapping; unresolved concerns
  block global readiness and remain in output context. Resolution status is not authenticated.

### Pending before release
Domain SME and control-owner acceptance; blind real-model task/routing/injection evaluations;
source-system integration, provenance and current-policy review; practitioner usability testing.
Passing deterministic tests is software evidence, not professional or deployment certification.

## [0.1.0] — 2026-07-17
Original prototype superseded. Prior execution/approval or completeness claims and fixtures are
withdrawn; no legacy packet is accepted as a current validated artifact.
