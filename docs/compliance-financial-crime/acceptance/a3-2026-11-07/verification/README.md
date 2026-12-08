# A3 verification

The compliance and shared acceptance suites passed 207 tests. The saved local rehearsal passed six cases across 14 commands and recorded four expected denials. It captures authority and audience checks, a missing installation, source cutoff handling, handoff behavior when a validator is unavailable, and restoration of a changed package. [Rehearsal results](../prepared/rehearsal/rehearsal-result.json)

The first readback encountered changes to three repository-wide catalog files since the A1 and A2 snapshots. Comparison against the frozen catalog copies found four changed Wealth Management entries. The 46 affected compliance package rows and their applicable overrides matched. The revised readback records old and current digests and checks the complete A3 snapshot against the current catalog. [Initial readback](attempts/initial-catalog-readback.log) · [Packet readback](packet-readback.json)

The readback exercises the assessment command with the saved snapshot, templates and rehearsal report. It compares the resulting JSON and Markdown byte for byte and checks the historical inventories and hashes. The A3 verification record advances the chain through the retained A2 record and binds the new packet, the source files and the observed command logs. [Verification record](result.json)

The institution's target configuration, permissions, integration captures, monitoring and recovery observations, and reviewer decisions are still due. The preparation record tracks 138 package review cells awaiting evidence. [Assessment](../prepared/assessment.json)
