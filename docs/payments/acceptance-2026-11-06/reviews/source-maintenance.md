Evidence member directory: profile-review-retest/ in [evidence.zip](../evidence.zip).

# Independent dated-profile retest — final revision

27 assertions passed, zero failed: the 23 original assertions plus four new boundary assertions. Execution comprises 11 direct selector calls, 14 direct inventory calls and two external CLI invocations. The four-registry inventory calls are not counted as additional independent cases.

All 13 original synthetic registry inputs were copied byte-for-byte into new case folders, including the two original failing cases. The original report, inputs and outputs remain untouched in `../profile-review/`. `original-oracle.json` preserves the original expected outcomes.

The original compact expiry-date input now produces four structured validation errors and zero current profiles. The original oracle expected `overdue`; the corrected contract rejects noncanonical dates explicitly. This fail-closed alternative was accepted and is recorded alongside the unchanged original oracle, not relabeled as matching the original expected output. An invalid profile is never counted as current.

The original empty source-reference string is rejected with zero current profiles. A new whitespace-only source-reference case is also rejected in all four registry files. Both original findings are resolved within this scope.

Three additional compact request-date checks establish consistent rejection: the selector raises a date-format error; the inventory command exits 2 with the canonical-format requirement; the native agent input validator exits 1 with `valid: false`. Existing canonical historical/current/future selection, expiration gaps, pre-first-review treatment and mutation isolation continue to pass.

Eight relevant canonical and native runtime files have matching before/after SHA-256 hashes in `source-before.json` and `source-after.json`. No source drift occurred during this run. The original controls were independently replayed again in `../controls-final/`.

This verifies local metadata handling and retained behavior. It does not authenticate source content, verify professional acceptance, establish deployment readiness or test arbitrary external rule packs.
