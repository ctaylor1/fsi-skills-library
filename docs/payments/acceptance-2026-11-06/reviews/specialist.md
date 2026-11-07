Evidence member directory: specialist-final/ in [evidence.zip](../evidence.zip).

# Payments specialist final replay — 2026-11-06

Repeated all 12 original specialist cases after the synchronized ISO-date-format validation correction. Inputs contain the original YYYY-MM-DD dates. All 12 inputs and outputs are byte-identical to `specialist-retest`.

**12 native cases, 39 CLI calls, 100 assertions passed.** Three calls are the same deliberate validation rejections for tampered authority, altered receipt and an execution request. No input mapping, arithmetic expectation or behavior assertion changed from the prior retest. This replay verifies valid-date behavior preservation; it is not a separate malformed-date regression test.

Runtime and reference snapshots cover **144 files**, with zero before/after differences during execution. Prior evidence remains unchanged: 112 original specialist artifacts and 115 specialist-retest artifacts match their retained manifests.

No implementation defect was demonstrated in this final replay. BR and CA retain refreshed public-source records and unresolved case-specific evidence. UPI remains overdue and its international-link proposal remains unsupported. Cross-border amounts, funding chronology, platform capacity, Kenya liability/backing and stablecoin evidence results are unchanged. All outputs remain analysis drafts without action or authority.

## Evidence

- `retest.py`: original input replay and CLI execution with the previously documented freshness assertion adaptation.
- `input-readback.json`: original input hashes and byte-equality checks.
- `comparison-to-retest.json`: all 12 inputs and outputs compared with the prior retest.
- `commands.json`: 39 commands and exit statuses.
- `assertions.json`: 100 passing results.
- `source-before.json`, `source-after.json`, `readback.json`: 144-file unchanged execution snapshot.
- `prior-evidence-readback.json`: original and retest preservation checks.
- Each case directory: native input, output, validator output, stderr and source manifest.

No repository or Insurance files were edited. This remains independent model evaluation of synthetic records, not qualified professional review, authenticated institution acceptance or deployment approval.
