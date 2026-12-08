# Payments acceptance sign-offs — current inputs needed

Updated 2026-11-08. The UPI public-source refresh is complete; it no longer needs
user-supplied material to close that bounded maintenance task. Qualified human and
institutional approvals have not been supplied. Software checks and public-source
reviews do not substitute for those decisions. Insurance remains outside this task.

The [recommended initial release](INITIAL-RELEASE-SCOPE.md) narrows the first review
to US-dollar merchant payment tracing, payout explanation and settlement
reconciliation using three existing packages. It maps named-role responsibilities
to S0–S6 decisions and a separate P1 pilot approval. The scope is proposed, all
reviewer names are unassigned and all sign-offs remain open.

## What the repository owner needs to provide

| Input | What to supply | What it enables |
| --- | --- | --- |
| First release or pilot scope | Selected Payments workflows, countries, rails, participant/customer types and institution or intended audience. State whether this is a reviewed library release, an internal evaluation, or an institutional pilot. | A scoped review packet. Countries and specialist models outside that scope can be excluded explicitly instead of requiring every reviewer for every package. |
| Named reviewers | Product/payment-operations owner, risk/control owner and qualified local legal/compliance reviewer where applicable. Add Treasury, fraud/model risk, accounting or digital-money specialists only for selected workflows; name an engineering/security owner for a pilot. Supply their roles and review authority. | Assignment of the relevant acceptance decisions. Preparing assignments does not authorize messages to reviewers. |
| Reviewable evidence | Approved de-identified normal, failure and uncertain-outcome cases; current authorized institution/rail rule references; independently established expected calculations, decisions or unresolved outcomes. Include applicable bank/PSP agreements and source-use permissions. | Professional review of actual workflows, source applicability and native handoffs. A license-restricted rule pack can stay in the institution's approved environment. |
| Pilot environment, if deployment is intended | Target host/model/version, selected integrations, read-only or draft-only permissions, test environment and accountable deployment owner. Supply approved test evidence or access through the institution's normal process. | Installation, permissions, source authentication, recovery, monitoring, accessibility and operational acceptance. Execution would require a separately scoped capability. |

Start with the first-release scope and reviewer names. The detailed case list and
review assignments can then be narrowed to those workflows. No production credentials
or customer identifiers are needed to make those initial decisions.

## Acceptance record required from each applicable reviewer

Each decision should identify the reviewed commit/source manifest, exact packages
and modes, jurisdictions/rails and case evidence. Record reviewer name, institution,
role/qualification and authority; review date; criteria and observed results;
accepted assumptions/exclusions; unresolved issues; and an explicit decision:
**accept**, **reject**, or **request changes**. Include allowed-use limits and
expiry/change triggers. A reviewer-name field without verifiable review authority
does not establish acceptance.

| Decision area | Current status | Evidence to review |
| --- | --- | --- |
| Product/operations quality and ownership | Not supplied | Representative bank, merchant and issuer cases in the selected scope; native handoff mapping; servicing/repair distinctions; corrected settlement-owner review requests. |
| Legal, country/rail and institution-source applicability | Not supplied | Current authorized rule versions/effective intervals, product/entity scope, participant access and case deadlines. Public UPI orientation does not close this gate. |
| Treasury, fraud/model risk, accounting and other specialist quality | Not supplied; applicability depends on chosen workflows | Funding chronology, mature labels/cohort definitions, accounting policies, legal-entity/currency conservation and instrument/provider constraints. |
| Model/workflow acceptance | Not supplied | Real-user task quality, activation precision/recall, with/without comparison, corrections/overrides, latency/cost and accessibility against agreed thresholds on the chosen host/model. |
| Deployment/operations | Not supplied; required for institutional deployment | Permissions, authenticated sources, idempotency and uncertain outcomes, failure recovery, monitoring/SLOs, support and rollback/change control in the actual environment. |
| Workbook/catalog reconciliation and release decision | Not performed by this follow-up | Repository owner's review of the source workbook/catalog and completed branch; timing of versioning, publishing and eventual merge remains the owner's decision. |

The [November 6 acceptance packet](acceptance-2026-11-06/README.md) and
[November 7 UPI follow-up](upi-refresh-2026-11-07/README.md) provide the existing
software evidence. All changes remain on the feature branch. A merge or publication
does not itself supply professional or deployment acceptance.
