---
name: cross-border-financial-crime-case-reviewer
description: >-
  Review a scoped cross-border financial-crime case from supplied multi-entity evidence,
  economic-event identities, chronology, jurisdiction and access mandates, hypotheses,
  counterevidence and minimized information requests. Use when a case spans jurisdictions;
  domestic investigation and information-sharing authorization retain their owners.
license: MIT
metadata:
  aws-fsi-category: "Compliance & Financial Crime"
  aws-fsi-skill-type: "Analysis and evaluation skills"
  aws-fsi-risk-tier: "R3"
  aws-fsi-archetype: "Investigate & casework"
  aws-fsi-agent-pattern: "Case agent + evidence bundle"
  aws-fsi-delivery-wave: "Wave 3 - regulated casework"
  aws-fsi-action-mode: "Read-only analysis"
  aws-fsi-scheduled-agent: "no"
  aws-fsi-baseline-status: "new"
  aws-fsi-human-approval: "required"
  aws-fsi-data-classification: "Explicit source-bound classification and audience; SAR and legal restrictions retained"
  aws-fsi-jurisdictions: "Explicit supplied sector/activity/entity/jurisdiction profile only; no legal default"
  aws-fsi-owner: "Mandated cross-border FIU investigator with local Legal and privacy owners"
  aws-fsi-primary-user: "Cross-border financial-crime investigator"
  aws-fsi-version: "0.1.0"
  aws-fsi-recertification-date: "2027-11-05"
  aws-fsi-runtime: "Python 3.10+ standard library; offline supplied JSON; enterprise access unverified"
---

# Cross-border financial-crime case review

Use this job to assemble a bounded case across participating legal entities and
jurisdictions. Read [input schema](references/input-schema.md) and
[domain rules](references/domain-rules.md) before choosing an event identity or
aggregation. Do not treat different documents, ledger entries or local cases as
different economic events without source-bound reconciliation.

1. Establish the native case, participants, period, expected economic-event population,
   local mandates, actual affected jurisdictions, source access and specialist profile.
   Read [controls](references/controls.md) for cutoff, confidentiality and unknowns.
2. Validate with [input validation](scripts/validate_input.py), then run
   [case assembly](scripts/calculate_or_transform.py). Preserve documentary conflicts,
   separate currency/accounting bases and source-bound alternative explanations.
3. Draft minimized information requests as review prerequisites only. A legal-profile
   assertion or access flag is not disclosure authorization. SAR or SAR-existence
   sharing is unsupported by this request method; local conflicts/limits stop it.
4. Validate the entire result with [output validation](scripts/validate_output.py)
   using --input for the separately retained original. Use the
   [output template](assets/output-template.md) and retain all open issues.

Read [source map](references/source-map.md) for dated reference limits and
[handoffs](references/handoffs.md) to return findings to case, information-sharing,
QA, privacy and Legal owners. No live data query, cross-border disclosure, filing,
case disposition or institutional acceptance is performed. Executable
[evaluations](evals/evals.json) cover native reconstruction and domain boundaries.
