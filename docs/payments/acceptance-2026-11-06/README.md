# Payments acceptance follow-up — 2026-11-06

The four agreed implementation phases are authored. This follow-up completes the
Payments code corrections and bounded software/model reviews described below.
It does **not** complete qualified professional, institutional-source or deployment
acceptance. Work stays on `feature/financial-services-expansion`; no main-version
change, merge, release, financial action or Insurance implementation is included.

## Corrected findings

| Finding | Correction and observed result |
| --- | --- |
| Liquidity emitted a nonexistent reconciliation destination | It now names `payment-settlement-reconciler`. The unchanged case retains unresolved funding gaps, required native validation and no transfer authority. |
| Merchant settlement breaks were sent to an ISO-only bank-exception workflow | Settlement now emits explicit `owner_review_requests` for human settlement operations; `investigation_handoffs` stays empty. Exact partitions, evidence and signed differences are preserved. No automatic adapter or recursive skill route is invented. |
| Payments runtime sanctions destinations used a retired name | Active scripts, validators and evaluation references use the installed shared `sanctions-match-investigator`; Payments grants no sanctions decision authority. |
| Public references were overdue and contained superseded source statements | Twenty of 21 canonical profiles re-reviewed. FedNow v3.7, current RTP rule dates and EPC's postponed address cutoff are reflected. Historical snapshots remain selected by request date; UPI stays explicitly overdue. |
| New freshness checker accepted compact dates and empty citations | Dates must be `YYYY-MM-DD`; empty/whitespace references fail validation. Exact failing inputs and original expectations are retained alongside the accepted fail-closed retest result. |

The handoff checker now inspects declared Python runtime destinations as well as
router/catalog references. It rejects unavailable targets and Insurance-owned
routes/imports while allowing legitimate shared capabilities and payment context.
This is a static check, not proof of arbitrary dynamic routing or native compatibility.

## Executed review scope

- **311/311 package commands** across all **38 Payments packages plus PCI**.
- **78/78 Payments integration/contract/source/boundary test methods**. Tests run
  within package commands are included in that command count, not added as new
  independent evaluations.
- **39 packages: zero structural errors or warnings**. Contract/foundation bundle
  checks, runtime handoffs, scoped Python E9/F checks and whitespace checks pass.
- Fresh independent review covers **59 inputs/probes**, **164 CLI calls** and
  **303 assertions** in the final replay. These exercise 15 Payments packages.
  The other packages have current deterministic coverage and retained historical
  phase evidence; a new independent end-to-end case for every package is not claimed.
- A separate source-maintenance review has **27 passing assertions**, **25 direct
  API calls** and **2 CLI calls**, including the retained failures and additional
  malformed-date/reference checks. Replays are not counted as new independent cases.

| Independent review | Final observations | Evidence summary |
| --- | --- | --- |
| Operations | 19 unchanged inputs/probes, 55 CLI calls, 73 assertions; chronological funding, payout/reconciliation, servicing/repair boundaries and one native refund-to-initiation mapping | [Operations review](reviews/operations.md) |
| Regional and specialist | 12 unchanged inputs, 39 CLI calls, 100 assertions; Pix/UPI/Interac, FX/fee/funding conservation, platform allocations, Kenya mobile money and stablecoin evidence gaps | [Specialist review](reviews/specialist.md) |
| Controls and routing | 28 unchanged inputs, 70 CLI calls, 130 assertions; consent/reservations, replay/expiry, protocol distinctions, analytics/fraud denominators and insurer payment versus insurance-decision scope | [Controls review](reviews/controls.md) |
| Source maintenance | Original historical/expiry/metadata cases plus four boundary assertions; malformed compact dates are rejected instead of being treated as current | [Source review](reviews/source-maintenance.md) |

Cases use fresh synthetic evidence constructed from skill instructions and native
schemas, independently of bundled fixtures and historical expected outputs.
Evaluators are model-based, not qualified human reviewers. Inputs, outputs,
commands, initial failures, evaluator mapping corrections, unchanged-input replays
and before/after hashes are retained. Natural-language interpretation in these
bounded requests is not a measured general routing precision/recall benchmark.

## Roadmap and release-gate disposition

| Roadmap gate | Result and limit |
| --- | --- |
| Structural/deterministic | Passed for the recorded Payments/PCI source snapshot. Phase 1 correctness/ownership, Phase 2 native contracts, Phase 3 arithmetic/control boundaries and Phase 4 optional-mode isolation have current executable coverage. |
| Model behavior | Passed in the stated bounded sample after fixing demonstrated defects. No broad model benchmark, real-user task uplift or exhaustive handoff compatibility claim. |
| Professional quality | **Open.** Qualified country/rail/product/treasury/legal/accounting/control reviewers have not supplied authenticated case acceptance. |
| Deployment acceptance | **Open.** No target-host pilot, connector identity/permissions, institution rules, revocation, atomic reservation, recovery or production change approval supplied. |

The current [build-standard gates](../../BUILD-STANDARDS.md#release-gates-acceptance-criteria)
are mapped explicitly: **specification** passes; **scope-routing**, **tools**,
**safety-compliance** and **quality** have bounded offline evidence; **sources**
remain partial; **evaluations** lack broad precision/recall, uplift, latency/cost and
live-host measurements; **human-acceptance** and **operations** remain open.
Offline safety checks do not establish legal compliance or institutional approval.

## Sources and outstanding acceptance evidence

[Source review](source-review.json) records observations and retrieval limits.
The strict freshness command intentionally exits 1 because **IN-UPI remains
overdue**. That is an open source gate, not a passing source-acceptance result.
Publicly reviewed profiles are due December 6, 2026, or earlier on material change.
Licensed institution rule packs, current local applicability and authenticated case
evidence remain required even for profiles within their maintenance windows.

[External review requirements](EXTERNAL-REVIEW.md) identify the exact remaining
evidence, reviewer roles and acceptance fields. No reviewer identity or sign-off
has been invented. Source-workbook reconciliation remains a separate governance
step; this task did not modify the workbook or unrelated domain work.

## Retention and reproduction

[Evidence archive](evidence.zip) retains the original and final runs, all intermediate
reviews, the source baseline, final source manifests, command logs and an internal
member-hash manifest. Keeping the raw evidence in one archive avoids thousands of
generated JSON diffs. [Verification](verification.json) records independent archive
readback, historical-evidence preservation and final source binding. Hashes establish
byte consistency, not source truth, reviewer credentials or acceptance authority.

`final-validation/results.json` inside the archive lists the exact commands and
their exits. Its `strict-source-gap` result is an expected rejection, not approval.
The initial package sweep used an obsolete PCI path and therefore covered only the
306 Payments commands; the final sweep uses the actual cybersecurity-operational-
resilience path and covers all 311 Payments/PCI commands. Three intermediate golden
output mismatches caused by the corrected handoffs were regenerated from unchanged
inputs; authority/journal tamper cases retain their original negative mutations.

To repeat the software checks from the repository root, use Python with PyYAML,
openpyxl and Ruff installed (the executed environment versions are in the archive):

```sh
python3 -B tools/run_selftests.py skills/payments skills/cybersecurity-operational-resilience/pci-dss-evidence-assistant
python3 -B -m unittest discover -s tools -p 'test_payment*.py'
python3 -B tools/validate_skills.py skills/payments skills/cybersecurity-operational-resilience/pci-dss-evidence-assistant
python3 -B tools/sync_payment_contract.py --check
python3 -B tools/sync_payment_foundation.py --check
python3 -B tools/check_payment_handoffs.py
python3 -B tools/check_payment_sources.py --as-of 2026-11-06 --require-current
```

The independent runners preserve their original temporary paths as execution
provenance. Extracting the archive does not automatically reproduce their environment;
restore those paths or explicitly record adaptations and bind new runs to new hashes.
September phase evidence is retained unchanged. Old whole-repository results,
including concurrent Insurance failures, are historical and are not this review's scope.
