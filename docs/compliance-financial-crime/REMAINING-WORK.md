# Remaining compliance and financial-crime work

The approved software roadmap has four implementation phases. Phase4 supplies the final
advanced specialist methods. Once the final verification record matches those source
files, **implementation phases remaining: 0**. This is software completion within the
published bounded support matrix, not completion of professional or production acceptance.

**Four externally owned acceptance steps remain.** They are workstreams under the
existing roadmap, not newly invented implementation phases or evidence of approval.

| Step | Remaining result | Accountable owners |
| --- | --- | --- |
| A1 — Source and method acceptance | Authenticate source/access/label provenance, approve applicable institutional sector/jurisdiction/method packs and reconcile the external workbook | Institutional Legal, Compliance and data owners |
| A2 — Specialist and behavioral acceptance | Independently assess representative conflict/incomplete/held-out cases, professional reasoning and narrative source fidelity across the six specialist methods | Qualified independent specialist reviewers |
| A3 — Deployment and operational controls | Establish lawful actual enterprise integrations, audience/authority boundaries, security/privacy, resilience, rollback, monitoring and procedures | Institutional platform, security, privacy and control owners |
| A4 — Release and continuing ownership | Review limitations/evidence, authorize the actual deployment scope, and own source updates, recertification and operating accountability | Release authority and professional owners |

Evidence preparation workflows are implemented for A1 through A4. The institution's
review and release decisions are still due. [Closeout tracker](acceptance/closeout.json)

- A1 records public source review, workbook reconciliation and the source and legal method
  evidence needed from institution owners. [A1 packet](acceptance/a1-2026-11-06/README.md)
- A2 records six specialist challenge suites and a behavioral review rubric. Independent
  held-out cases, actual narratives and qualified reviews remain due. [A2 packet](acceptance/a2-2026-11-06/README.md)
- A3 binds the deployment review to an exact candidate and configuration. It records six
  passing local rehearsal cases and 138 package reviews awaiting evidence from the actual
  environment. [A3 packet](acceptance/a3-2026-11-07/README.md)
- A4 records the release inventory, three prerequisite decision slots, one release decision
  slot and 46 continuing ownership assignments. All await institutional records.
  [A4 packet](acceptance/a4-2026-11-08/README.md)

**Zero workflows remain to implement. All four formal acceptance steps remain open.**
Run `python3 tools/report_compliance_completion.py` for the count, or add `--json`.
The report verifies the retained Phase4 record and its source/governance verification
addenda against the current source files. It grants no approval or release and cannot
close acceptance through a local status flag. Missing or changed verification evidence
keeps the implementation phase open in that report.

No institutional owners, live data permissions, approved law packs, qualified acceptance
opinions or production release were supplied or established in this implementation.
Some deployment work may require additional engineering after an institution defines
its environment; no further numbered software phase is currently authorized or planned.
See [implementation plan](IMPLEMENTATION-PLAN.md), [specialist support](SPECIALIST-SUPPORT-MATRIX.md)
and [verification](phase4-validation/README.md).
