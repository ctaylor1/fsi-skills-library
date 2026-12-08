# Phase 5 — Acceptance evidence and readiness tooling

This is a continuation after the original four package-delivery phases. It
implements the next local evaluation/readiness work from the blueprint's Phase 3.4
and acceptance requirements; it does not rewrite the original four-phase plan.

The new [readiness adapter](../../tools/ir_readiness_lib.py) inventories the 42
research-owned packages and two adjacent software dependencies. It verifies exact
package files and manifests, native/canonical/catalog versions, shared ownership,
the nine adapter definitions and all 27 representative request definitions. Its
snapshot also binds evaluation contracts, shared controls and the readiness tools.
Adapter/family inventory is explicitly separate from workflow execution.

The [new portable entrypoint](../../tools/run_ir_readiness_portable.py) uses the
existing shared isolated executor to retain actual command observations and source/
copy integrity checks. It does not change the earlier IR runner's interface or
historical reports. Existing runtime mechanisms are reused without modifying the
shared acceptance or execution cores.

The [dossier command](../../tools/check_ir_readiness.py) combines software evidence
with explicitly scoped review receipts and [workflow observations](../../tools/ir_observations.py).
Unknown scope and missing evidence remain visible. It retains rejected/conflicting
reviews, refuses stale or altered evidence, and keeps accepted assertions unverified.
Synthetic measurements remain separate, unmeasured fields stay null, and no
comparative uplift or authority is inferred. Output directories must be new, and
saved artifacts are read back.

The stricter checks exposed eight IR catalog entries without explicit versions:
the three Phase 3 additions and five Phase 4 specialist additions. Their native
and canonical versions already agreed on `0.1.0`. Approved catalog overrides and
addition records now carry those same versions. No native package was changed;
the exact [metadata delta](phase5-validation/catalog-version-repair.json) proves
all other catalog record fields were preserved during the repair.

The [acceptance guide](acceptance/README.md) documents contracts and reproduction.
[Validation evidence](phase5-validation/README.md) retains regression tests, the
actual portable run, independent forward use, missing-evidence dossier and historical
preservation. The [remaining-work register](remaining-work.md) keeps the count finite:
zero original package-delivery phases remain; four external acceptance/authorization
gate types remain for a defined institutional scope.
