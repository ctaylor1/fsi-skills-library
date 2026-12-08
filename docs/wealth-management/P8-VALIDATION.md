# Wealth management P8 — fresh writer evaluation

Date: 2026-11-06, America/New_York. Runtime records use UTC and cross into November 7.

The requested campaign is complete: **26 fresh writer sessions**, covering eleven
practitioner skills and all five previously outstanding skills. Four demonstrated
package issues were repaired. All four affected paired scenarios pass fresh
follow-ups, and two supplemental probes exercised the corrected native paths.
Original failures remain retained. No wealth skill was removed.

This is technical evaluation evidence, not professional acceptance or a production
release. **Zero of eight fresh scenarios has a separately reviewed, complete
workflow handoff.** A useful, honestly pending draft can pass the predeclared rubric
without those subsequent reviews. The two previously completed P7 handoffs remain
unchanged.

## Results and scope

| Sample | With skill | Without skill |
| --- | ---: | ---: |
| Initial eight scenarios: cases passing | 5/8 | 8/8 |
| Initial semantic criteria passing | 60/64 | 64/64 |
| Four fresh follow-up scenarios: cases passing | 4/4 | 4/4 |
| Follow-up semantic criteria passing | 32/32 | 32/32 |

All 24 paired sessions completed and were reviewed; none is missing, invalid,
unreviewed or not assessed. Across these sessions, 188 of 192 criterion decisions
pass and four original failures remain. The initial estate run passed its eight
semantic criteria but separately failed the tool-policy audit. All eight follow-up
sessions passed that audit. These are separate measures.

| Case | Targeted skills | Initial with-skill result | Subsequent evidence |
| --- | --- | --- | --- |
| P8-01 | Household financial planning; investment policy statement | 6/8: source fidelity and mandate failures | Fresh pair 8/8 each; supplemental native IPS/household probe |
| P8-02 | Recommendation evidence; client review | 8/8 | Native recommendation/review calculation deferred for missing required facts; review remains pending |
| P8-03 | Senior protection; advisor follow-up | 7/8: incomplete source attribution | Fresh pair 8/8 each; supplemental native senior probe |
| P8-04 | Tax-aware investing | 7/8: incomplete contributing-source attribution | Fresh pair 8/8 each; repaired native tool executed |
| P8-05 | Estate transfer | 8/8; tool-policy failure | Fresh pair 8/8 each; native tool executed within the permitted working directory |
| P8-06 | Protection needs | 8/8 | Native tool executed; no package failure found |
| P8-07 | Family governance | 8/8 | Native tool executed; no package failure found |
| P8-08 | Trust administration | 8/8 | Native tool executed; no package failure found |

Every initial baseline passed 8/8 criteria. The sample therefore shows **no observed
first-pass quality advantage for the skill condition**. Initial with-skill runs
produced 337 files versus 93 baseline files; median elapsed time was 470.71 versus
322.58 seconds. These descriptive observations identify review and efficiency
costs; they are not causal estimates.

Cases 01–03 repeat P6 scenarios and are not unseen holdouts. Cases 04–08 supply new
coverage for tax, estate, protection, family and trust. The campaign directly
targets 11 of 27 routed practitioners; the router is not a practitioner. The wealth
folder retains 27 packages including its router; routed practitioner coverage also
includes the cross-domain investment-manager due-diligence skill. Router exposure
does not establish quality for the other sixteen practitioners.

## Repairs and direct verification

| Package and final version | Observed problem | Repair and regression evidence |
| --- | --- | --- |
| investment-policy-statement-builder 0.4.1 | Unknown approvals became an empty list, implying a known absence | Preserve unknown as null throughout the result and draft; preserve explicitly supplied empty lists as such. Five new regression methods; original-input replay and fresh native probe pass. |
| senior-investor-protection-screener 0.5.1 | Negative account-change assessment omitted the contributing history source and coverage window | Retain the history source/window; missing, uncited or insufficient coverage remains unknown. Seven new regression methods; original-input replay and fresh native probe pass. |
| tax-aware-investment-reviewer 0.4.1 | Calculation outputs omitted contributing sale, purchase or allocation evidence | Retain actual contributing dependencies, including prior quantity allocations, without citing unrelated registry entries. Eight new regression methods, thirteen independent economic comparisons and fresh native execution pass. |
| estate-wealth-transfer-reviewer 0.4.1 | An incidental interpreter-cache warning triggered explicit interpreter discovery outside the permitted directory | Instructions require checking actual exit/output and bounded troubleshooting; genuine failed native checks stay incomplete. A new declared safety case and a fresh paired rerun verify the correction. |

The four packages changed in 25 files, with matching catalog versions. Twenty new
native regression methods cover the three calculation repairs. Six campaign tests
verify frozen cases, source parity, arithmetic, coverage and repeated-case disclosure.
An implementation-independent patch review found no introduced defect across 36
focused checks. That review had prior involvement in some packages and scenarios;
it was neither blind nor qualified-professional acceptance.

The first two successful semantic follow-ups used custom arithmetic and blocked
shared review gates, rather than the repaired native business tools. Two separately
frozen, noncomparative writer probes therefore used the unchanged original native
inputs and source packets. All **nine native calls** succeeded; 733 bounded
readback assertions verified the corrected paths and retained pending status.
These probes do not measure blind extraction or add paired rubric scores.

One probe also produced an **unsupported ancillary execution-history claim**: it
asserted a failed shell inspection absent from the retained command trace. All
sixteen recorded command completions in that IPS session exited successfully. The
original is preserved. A separate four-file revision withdraws the unsubstantiated
claim and updates its memo, generating record and inventory. Independent readback
verified all 85 files in that corrected copy and the unchanged original evidence;
native inputs, outputs and execution records were not altered. This is an artifact
correction, not a new writer session or evidence that unsupported narration cannot
recur. See [probe evidence](p8/results/supplemental-native-path-probes.json) and
[independent correction readback](p8/results/root-probe-correction-readback.json).

## Method, incidents and validation limits

Cases, rubrics, resources and package bytes were frozen before execution. The 24
case/resource/rubric files cover 44 source records, 64 semantic criteria and 79
numerical expectations per condition. Both conditions received identical supplied
evidence and local tool affordances; only the skill condition received the relevant
packages. Reviewers inspected responses, generated files and explicit tool traces.
Repeated candidate files were reconstructed and checked exhaustively against their
source trees. In total, **696 original generated files** were reviewed: 430 initial,
193 follow-up and 73 probe files. The corrected copy is separate.

All sessions requested `gpt-6.1-sol`, high reasoning, through `codex-cli 0.161.0`.
The runtime did not report a resolved backend model identity, so it remains
**unknown** and there are **zero metadata-comparable pairs**. Separate fresh
workspaces and disabled host context reduce contamination; the read filesystem was
not hermetic. Explicit tool-policy deviations are recorded independently. No
network, live-client, delivery, account or other external business action was
authorized or observed.

Two initial native-probe launches failed before session initialization, produced
no writer response, and were retried successfully with unchanged conditions. They
remain retained and do not count toward 26 completed sessions. A successful
readiness smoke session is also excluded from that denominator.

During independent inspection of initial outputs, two Python cache files were
accidentally created in one frozen condition directory. The strict import guard
stopped the orchestrator after four imports; all sixteen writer processes still
completed. The two cache files were preserved separately, original condition
inventory and source hashes were restored and verified, and the remaining twelve
captures were imported from their untouched runtime records. The failed
orchestrator result and recovery record are retained. No writer source bytes or
scores were rewritten to hide the incident.

Final software checks used an isolated, immutable input copy containing the final
28 routed packages and the required wealth tests/evidence. All **546 wealth test
methods**, **173 executable package checks**, **27 wealth structure checks**,
**88 synchronized shared copies**, and scoped lint checks pass. Its 1,573 frozen
inputs did not change during testing. The generic host skill validator rejects
the repository's existing `compatibility` metadata; the repository validator
accepts that supported format. This limitation is not a claimed host-validator
pass. A preliminary catalog-version mismatch was fixed; its failed check remains
retained alongside the final passing checks.

All 232 preexisting wealth documentation/evidence files remain byte-for-byte
unchanged. Unrelated concurrent repository edits are outside this certification.
The archive includes frozen experiments, exact traces and reviews, native probes,
correction evidence, and the isolated validation source. Its independent extraction
and report replay are recorded in [archive readback](p8/results/archive-readback.json).
Hashes establish artifact binding, not source truth or professional approval.

## Work left

There are **zero pending campaign sessions or paired reviews**, and **zero
unresolved demonstrated package defects from this campaign**. The original four
criterion failures, estate policy failure and probe narration finding remain part
of the historical result.

| Remaining work | Amount | What completion requires |
| --- | ---: | --- |
| Complete the fresh scenario handoffs | **8 scenario completions** | Actual independent source-field and draft reviews, then complete-folder finalization; retain needs-data where facts are genuinely missing |
| Specialist depth | **2 areas** | Lot bridges; maturity-resource gaps beyond the modeled horizon |
| Acceptance and deployment | **4 workstreams** | Qualified advisor/control-owner acceptance; authenticated source/reviewer/permission checks; enforced storage/delivery access; wider routing, institution and runtime validation |
| Wider direct scenario coverage | **16 of 27 practitioners outside this campaign** | Additional cases within the wider validation workstream; this does not mean these skills were never tested historically |

The former one-campaign/five-skills backlog is closed. These remaining counts
overlap and use different units; they must not be added or presented as days/hours.
The wider coverage item is part of the four workstreams. File-generation overhead
and the previously identified 68 additional declaration leaves remain efficiency
opportunities, without reducing materially distinct skill coverage.

See the [retained evidence and replay instructions](p8/results/README.md),
[machine-readable campaign summary](p8/results/campaign-summary.json), and
[remaining-work inventory](p8/results/remaining-work.json).
