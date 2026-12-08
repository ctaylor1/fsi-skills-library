# A1 verification evidence

The executed checks cover source-reference/governance changes and the new acceptance
preparation/checking tools. They establish bounded software and artifact consistency,
not source truth, source rights, legal interpretation, institutional acceptance or
release authority. The checkout already contained other work; the initial source-state
snapshot records that baseline.

- 89 compliance tests (70 existing integration tests and 19 A1 tests).
- 52 independent chain/shared-core tests (37 chain/report tests and 15 shared-core tests).
- Portable checks across all 46 affected packages: 331 commands, including native suites.
- Resource pins, ownership/routing and metadata for 46 packages: no errors or warnings.
- Contributor policy tree check.
- Readback of the saved assessment against current package/control bytes and 17 packet
  consistency/preservation assertions, including 12 retained independent workbook checks.

The readback confirms all 3,818 historical Phase1–4 evidence files and all 336 affected
native script files match the pre-A1 state. There are no added or removed native scripts.
The original local workbook and the 38 copied workbook-audit artifacts retain their
recorded hashes. OneDrive cloud latest status and cloud approval remain unverified.

Each `*.command.json` retains the exact command, expected/actual exit and output-log
hash. [packet-readback.json](packet-readback.json) and [portable-results.json](portable-results.json)
retain detailed observations. Test cases use synthetic adversarial assertions; they
are not qualified institutional review records.

[result.json](result.json) is a governance verification addendum to the original Phase4
result. The [ledger](../../implementation-verification-ledger.json) selects the retained
baseline and additive records. The addendum preserves every earlier source binding,
records every changed/new binding, binds the command logs and rejects changes to native
Python, method configs/fixtures or roadmap declarations. Current package/reference pins
are refreshed; archived evidence is never edited to disguise drift. This hash chain
checks local artifact coherence; it is not reviewer authentication or a signed attestation.

Use `python3 tools/report_compliance_completion.py --json` to inspect the current chain.
It reports 0 implementation phases remaining and 4 institutional acceptance steps open
when the actual bound files match. A later change requires fresh appropriate checks and
a new exact verification transition, preserving earlier failures and unresolved findings.
The separate A1 assessment must be reprepared after package/control changes.
