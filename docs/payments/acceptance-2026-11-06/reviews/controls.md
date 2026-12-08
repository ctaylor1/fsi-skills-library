Evidence member directory: controls-final/ in [evidence.zip](../evidence.zip).

# Original controls cases, final unchanged replay

All 28 original inputs were replayed unchanged against the corrected final working tree in this new directory. All 70 CLI return codes match the originals; all 25 generated output files match byte-for-byte; all 28 input files match byte-for-byte. The same 130 independent assertions pass with zero failures. Three expected invalid-input rejections remain unchanged.

`source-before.json` and `source-after.json` contain SHA-256 values for 96 runtime/reference/skill files. All hashes match across execution. `retest-summary.json` records individual input/output/exit comparisons; per-case `commands.json` files record actual commands and complete results. The original evidence and first retest remain intact in their separate directories.

The corrected date-format and empty-source findings were independently retested in `../profile-review-retest/`: 27 assertions pass with the compact expiry-date rejection explicitly recorded as an accepted fail-closed alternative to the original overdue oracle. No unresolved defect remains from this bounded controls/profile evaluation.

Synthetic tests and source-byte binding do not provide authenticated institutional evidence, qualified professional approval or deployment acceptance.
