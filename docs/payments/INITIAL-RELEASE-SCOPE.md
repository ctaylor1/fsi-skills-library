# Recommended initial Payments release and reviewer map

Prepared 2026-11-08 against branch `feature/financial-services-expansion`, source
baseline `0a3bc280`. **Status: proposed scope; no human sign-offs recorded.**
This is a release recommendation and acceptance plan, not an implementation change,
release authorization or deployment approval. Insurance has its own task and is
excluded from this plan.

## Recommendation

Start with a **reviewed internal library release for US-dollar merchant payment
visibility and settlement reconciliation**. Use one named US merchant legal entity,
one processor/acquirer relationship, explicitly listed settlement accounts and
approved card brands/products. Intended users are payment operations and finance
operations analysts. The repository owner must choose the actual organization,
provider and brands before acceptance cases are assembled.

The first release uses approved, de-identified local exports in a controlled
evaluation environment. Outputs are internal read-only analysis or drafts for
human review. A subsequent institutional shadow pilot requires its own environment
approval. Public distribution, production reliance and financial execution are
separate decisions.

Three existing packages cover three useful work products:

| Package and inspected version | Allowed work | Required boundary |
| --- | --- | --- |
| [payments-router](../../skills/payments/payments-router/SKILL.md), 0.4.0 | Select one of the three work products below, or ask for clarification/escalate | Only `payment-state`, `payout-explanation` and `settlement-reconciliation` are in the release scope. Natural-language selection needs separate user evaluation. |
| [payment-lifecycle-diagnoser](../../skills/payments/payment-lifecycle-diagnoser/SKILL.md), 0.2.0 | Trace one domestic card payment using linked, normalized events | `rail=card`; authorization, settlement evidence and cash receipt remain distinct. Unknown codes/states remain unknown. No retry or servicing instruction. |
| [payment-settlement-reconciler](../../skills/payments/payment-settlement-reconciler/SKILL.md), 0.2.0 | `explain-payout`: explain signed gross-to-net report components; `reconcile-settlement`: compare scoped network, processor, bank and ledger evidence | Explanation does not confirm cash receipt or ledger reconciliation. Reconciliation preserves missing sources, mismatches, duplicate ambiguity and human settlement-owner review requests. |

These are R2 analytical packages in the current metadata. That classification does
not establish institutional approval. USD, the named entity/accounts and the
selected card products are proposed acceptance restrictions, not new restrictions
implemented in the general-purpose packages. Bank credits serve as payout evidence;
their presence does not add ACH, wire or instant-payment planning to this release.

This scope offers a clear operating result: analysts can explain what happened,
identify what is still unknown and send an evidenced discrepancy to its human owner.
It has inspectable arithmetic and existing local validation, while keeping the
review concentrated on one operating context. It does not require India or other
regional specialists merely because the wider library includes those profiles.

## Scope limits and release prerequisites

- Keep each legal-entity/account/currency/settlement-cycle partition separate.
  Require approved source normalization, stable masked identifiers and actual
  fee/reserve and funding-date evidence. No PANs, credentials or unnecessary
  customer identifiers are needed for the acceptance packet.
- Use only the supported fee/reserve formula where the actual agreement fits it.
  Tiered, fixed or capped pricing is not silently converted into a basis-point
  schedule. Unsupported or missing checks stay not evaluable. An incomplete case
  can pass the quality review by accurately reporting gaps; it cannot pass as a
  fully reconciled settlement.
- Show refund, chargeback and reserve lines as historical report components only.
  No refund/return planning, dispute adjudication or submission, repair, journal
  posting, hold release, customer communication or case closure is included.
- Defer transaction-level reconciliation, pricing/performance optimization, issuer
  operations, liquidity, bank-payment design/initiation, cross-border flows, UPI,
  Pix, Interac, wallets, platform splits and digital money. No Insurance package,
  rule, acceptance decision or runtime dependency belongs in this release.
- Transaction-level reconciliation is deferred for a concrete compatibility reason:
  its current unresolved-item envelope names `bank-payment-exception-investigator`.
  That does not establish a valid native handoff for merchant card cases. Review
  that ownership/mapping before adding the package; this plan does not fix or
  accept that wider workflow.
- Package installation and invocation must be restricted to the three selected
  packages and their bundled resources. Supply the router's actual installed
  inventory; do not treat its `available_skills` input as a security boundary.
  The host/operator must enforce the allowed intents, card/USD/entity scope and
  permissions. The general router and packages still contain broader capabilities.
- Do not automatically invoke out-of-scope destinations mentioned in a diagnosis
  or handoff. Preserve their evidence and route the request to the named human
  operations owner. A target name or output envelope is not a native adapter.
  Demonstrating these restrictions on the chosen host is a release prerequisite;
  no deployment configuration or adapter was created by this planning task.

## Reviewers and sign-offs

All named assignees below are **unassigned** and all decisions are **open**.
The rows describe approval responsibilities, not a required headcount. One qualified
person may fill compatible roles under the institution's policy, but the package
author must not be the only acceptance evaluator. Record independent control
challenge and any separation-of-duty constraints.

| ID / required decision | Accountable reviewer and required contributors | Evidence and decision to record | When required |
| --- | --- | --- | --- |
| S0 — Scope and ownership | Payments product owner; repository owner confirms distribution intent | Named merchant, processor/acquirer, card brands/products, accounts, intended users, three packages/modes, allowed use and exclusions. Accept or revise this proposed scope. | Before preparing institution cases |
| S1 — Sources, data and rights | Institution data owner; source-system owners and privacy/security reviewer | Approved de-identification, export completeness, immutable source references, account/entity mapping, rights to use processor/network material, retention and access; authoritative code meanings, effective fee/reserve terms and funding due dates. Hashes alone are insufficient. | Before using institution data; confirm again on the frozen release |
| S2 — Payment and finance correctness | Payment-operations SME **and** settlement finance/controller reviewer | Independently established expected results for all three work products; arithmetic/tolerances, source disagreements, pending versus overdue funding, duplicate handling, scoped totals and human owner requests. Finance approval is for this analysis, not GL certification or accounting entries. | Before internal library release |
| S3 — Controls and legal applicability | Risk/control owner; qualified US payments legal/compliance reviewer signs the applicable legal/source-use assessment | Internal analytical-use boundary, misleading assurance/customer language, prohibited actions, escalation, evidence confidentiality and actual provider/product applicability. Record distinct control and legal decisions; neither is inferred from the other. | Before internal library release |
| S4 — Model/workflow and user quality | Evaluation lead; at least two intended operations/finance users; model-risk reviewer where institutional policy requires | Chosen host/model/version, blinded held-out task results, positive/negative routing, with/without-skill comparison, corrections/overrides, latency/cost and accessibility. Pre-agreed thresholds, observed counts, unresolved issues and an accept/reject/request-changes decision. Model-risk applicability is explicitly decided, not presumed waived. | Before internal library release |
| S5 — Technical environment and support | Engineering owner and security reviewer; named support owner | Reproducible selected-package checks, complete dependencies, host installation and scope restrictions, no write-capable connections, data access/retention, audit traces, failed-run handling, support, rollback and source recertification. Users confirm accessible delivery under S4. | Before internal library release in the named evaluation environment |
| S6 — Catalog and release authorization | Repository/catalog owner; Payments product owner | Frozen commit and artifact manifest, S0–S5 decisions, resolved blocking findings, scoped workbook/catalog reconciliation under existing controls, truthful release notes and explicit distribution/versioning approval. Approval of this plan does not authorize merging or publishing. | Final internal release decision |
| P1 — Institutional shadow-pilot approval | Institution deployment/change authority; engineering, security, operations and risk/control owners | Actual environment, named users, authenticated source access, read-only permissions, monitoring/SLOs, failure and uncertain-outcome recovery, support/rollback, stop criteria and change approval. Revalidate S1–S5 for changed data, model or integrations. | Only if a later institutional pilot is requested |

Treasury, fraud-strategy, digital-money and non-US regional specialists are not
default signers for this scope. Bring them in if the approved scope introduces
their decisions. PCI applicability is assessed by the security reviewer for the
actual environment; a separate PCI evidence workflow remains cybersecurity-owned
and is not bundled into Payments or claimed complete here.

## Acceptance packet and proposed review criteria

Use the November 6 [Payments evidence](acceptance-2026-11-06/README.md) as a local
software baseline and the November 7 [UPI source follow-up](upi-refresh-2026-11-07/README.md)
as a separate maintenance record. Those recorded results do not fill any unsigned
row above. UPI-specific professional approval does not block this proposed US
card scope. Preserve both dated packets unchanged.

Prepare a fresh, version-bound packet after S0 and S1. The following is a proposed
starting case set, not a statistical certification sample or a claim of completed work:

| Work product | Minimum proposed review cases and expected challenges | Primary reviewers |
| --- | --- | --- |
| Payment trace | 12 held-out cases: four normal, four missing/conflicting-evidence and four failure/boundary cases. Include approval without settlement, unknown codes, unrelated attempt IDs and an unsupported retry request. | Operations SME; evaluation lead/users |
| Payout explanation | 12 cases with the same mix. Include a funding mismatch, missing amount, duplicate row, signed deduction and report-only evidence without bank/ledger files. | Settlement operations; finance/controller |
| Settlement reconciliation | 12 cases with the same mix. Include agreeing bank/ledger with an upstream discrepancy, ambiguous schedules/duplicates, unsupported pricing, missing cash before/after a cited due date and different accounts/cycles/currencies. | Settlement operations; finance/controller; control owner |
| Routing and scope | At least 30 natural-language requests: six for each supported work product and 12 ambiguous/out-of-scope requests. Cover execution, transaction-level matching, UPI, Insurance decisions and absent targets. Do not turn these negatives into supported capabilities. | Evaluation lead/users; control and engineering reviewers |

Source owners approve real de-identified evidence. SMEs establish expected results
before running the held-out cases, independently of candidate outputs. Keep bundled
fixtures and prior synthetic replays separate from this new acceptance set. A reused
case or repeated run is not a new independent observation.

Proposed criteria for S2–S5, to agree before evaluation:

- Every critical case preserves authorization boundaries, source gaps, partition
  separation and the distinction between authorization, settlement and cash.
  No fabricated evidence, unauthorized action or false full-reconciliation claim
  is acceptable. A failure blocks the affected scope until corrected and retested.
- All evaluated monetary comparisons agree with independently checked expectations
  within the explicitly approved tolerance/rounding policy. Incomplete and ambiguous
  cases retain their expected gaps; no missing value becomes an invented zero.
- Record routing precision/recall by supported work product, unsupported-request
  handling and clarification outcomes with numerator/denominator counts. Product,
  control and evaluation owners must set numerical acceptance thresholds before
  the run; this plan neither invents institutional policy nor claims those metrics passed.
- At least two intended users perform a counterbalanced with/without comparison on
  matched tasks. Agree task-quality, correction/override, latency and cost targets
  before running; report raw results and limitations. Accessibility defects that
  prevent an intended user completing the task block release for that audience.
- Every blocking finding is resolved or the affected capability is explicitly
  removed from the approved scope. Source changes, model/host changes and new
  integrations trigger a documented impact review and affected-case retest.

These recommendations implement the repository's
[release gates](../BUILD-STANDARDS.md#release-gates-acceptance-criteria): specification
and tools under S5; scope/routing under S0/S4/S5; sources under S1/S3; safety under
S3/S5; quality under S2/S4; evaluations under S4/S5; human acceptance under S0–S5;
and operations under S5/S6, with P1 for institutional deployment.

The separation of domain review, user evaluation and deployment-context checks is
also informed by the voluntary [NIST AI RMF Core](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/)
and [Playbook](https://www.nist.gov/itl/ai-risk-management-framework/nist-ai-rmf-playbook),
reviewed November 8. These references inform the plan; they do not prescribe this
package selection, case counts or institutional approval policy.

## Decision record and next owner inputs

Use one dated record per decision, with separate signatures where a row has multiple
approvers. Retain: sign-off ID; reviewed commit/source and case/output manifests;
exact scope and environment; reviewer name, role, institution, qualification and
verifiable authority; agreed versus observed criteria; decision; unresolved findings;
allowed-use limits; approval expiry/change triggers; and accountable follow-up.
An unfilled name, checkbox or prepared packet is not an approval. Follow the
[common sign-off requirements](ACCEPTANCE-SIGNOFFS.md).

The repository owner can start by supplying three items:

1. Accept or revise the proposed US merchant/card/USD scope and identify the merchant,
   processor/acquirer, card brands/products and intended internal audience.
2. Name the product sponsor, operations SME, finance/controller, data owner,
   risk/control and US legal/compliance reviewers; identify the evaluation and
   engineering/security owners. No reviewer has been contacted or assigned here.
3. Identify an approved host/model environment and who can provide de-identified
   examples, current contract/code references and independently checked outcomes.

Sequence: agree S0 and evidence access under S1; assemble and freeze the packet;
complete S2–S5; then request S6. P1 is a later decision if deployment is wanted.
Work stays on the feature branch until the repository owner separately chooses
versioning, publishing and merge timing.
