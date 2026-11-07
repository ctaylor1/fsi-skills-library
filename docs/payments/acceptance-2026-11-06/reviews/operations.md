Evidence member directory: operations-final/ in [evidence.zip](../evidence.zip).

# Final Payments operations replay — 2026-11-06

Result: **73/73 acceptance assertions pass**, and every captured output stream matches the preceding corrected-source retest exactly. No new defect was observed within this bounded evaluation.

This replay follows synchronization of strict YYYY-MM-DD source-date validation. It uses the same valid-date inputs; it does not independently test compact-date rejection.

- **19 byte-identical retained input files:** 18 complete input/helper/output cases plus one obsolete native-handoff rejection probe.
- **55 CLI calls:** all expected exit codes preserved. The unknown-outcome repair input/helper and obsolete bank-exception native input remain intentionally rejected; the accurately rejected repair artifact still validates.
- **110 captured stdout/stderr streams:** byte-identical to `operations-retest`, with SHA256 comparisons in `output-readback.json`.
- **156 package source files:** before/after SHA256 snapshots show zero differences across execution, recorded in `source-readback.json`.
- Both original handoff defects remain corrected: liquidity names the available settlement package; merchant mismatches create scoped human settlement-operations review requests instead of an incompatible bank ISO workflow handoff.
- Current-date liquidity preserves USD200 base/500 delayed-inflow peak shortfalls and no authority. Historical liquidity and servicing domain outputs remain unchanged. Refund-to-initiation native validation passes with missing evidence and supplied upstream issues retained.

The original evaluation and prior retest remain intact in sibling directories. This evaluator made no repository edits and used no Insurance workflow. The results establish bounded model/software behavior and artifact consistency; they do not confer qualified-human, institution or deployment acceptance.
