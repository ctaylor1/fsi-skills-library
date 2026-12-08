# Asset Management Phase 7 — remediation and implementation closeout

This November 5, 2026 follow-on addresses the two observed Phase 6 derivatives gaps
and reconciles the completed AM portfolio with its planning source. The portfolio
remains at 64 packages. The original Phase 1–4 feature additions are complete;
institutional and production acceptance remain separate work.

## Derivatives correction

`portfolio-hedge-reviewer` is version **0.3.1**. Its entrypoint, advanced workflow and
output template now require the completion handoff to distinguish licensed data-use
permissions and authorized engine access from model acceptance and benchmark
validation. Missing dependencies retain their owner, evidence gap and next action.
The instruction preserves bounded review of supplied records; it does not imply
that an offline draft can obtain fresh data or invoke an engine.

The calculator CLI now reports expected file, JSON and domain-input errors through
concise diagnostics and a nonzero exit, with no calculation output or traceback.
It avoids echoing confidential input facts. Programmatic exceptions, valid legacy
and advanced calculations, valid unavailable-engine outputs and self-tests retain
their existing contracts. Unexpected programming/dependency failures are not
silently converted to input errors.

Eighteen focused regression tests cover those behaviors. The package adds one
portable incomplete-engine check and retains the existing golden outputs. Version
metadata, canonical catalog records and the generated package manifest are aligned.

## New evaluation and provenance evidence

The [Phase 7 trial](phase7-validation/README.md) freezes the patched package against
the unchanged Phase 6 failed prompt/criteria plus a separate FX-option scenario.
Fresh respondents receive only public task materials; different reviewers assess
their first responses against fourteen private criteria. The earlier 39/40 result,
failed response and calculator exception remain unchanged historical evidence.
The new trial is a targeted regression and limited transfer check, not an estimate
of general model performance or causal skill uplift.

Both fresh cases pass all **14/14 criteria**. Their first responses explicitly
separate licensed data use, engine access, model acceptance and benchmark evidence,
and stop after native input rejection without fabricating calculations. The exact
Phase 6 rejected input also receives a controlled calculator rejection under 0.3.1;
the [repaired replay](phase7-validation/repaired-replay/report.json) retains that
observation separately from the model trial.

The planning-workbook reconciliation retains source hashes, original/current
ownership lineage, isolated catalog builds and a non-applied maintenance proposal.
It also exposed catalog-version omissions and an outdated router version, repaired
from the installed skill metadata with a new AM version-parity check. No financial
method or professional approval was inferred from those metadata corrections.

All 395 effective catalog records agree with isolated reconstruction; the scoped
comparison covers 64 AM packages and four moved owners. A separate
[raw-XML audit](phase7-validation/workbook-independent-audit.md) passes 14 lineage,
version and proposal checks. Final verification passes **784 portable commands
across 93 affected packages** and **1,779 repository tests**. The current dossier
has matching software evidence and still records 576 missing institutional gate
entries. The [validation record](phase7-validation/README.md) explains each count.

## How much remains

The [remaining-work ledger](REMAINING-WORK.md) gives the verified closeout counts
and separates finite repository tasks from the evidence needed for actual use.
It identifies the 584 AM nonexecuted evaluation declarations separately from the
899 declarations across AM and adjacent packages, and the 576 missing institutional
gate entries separately from software and diagnostic reviews. These are inventories,
not effort estimates or an implied requirement for 576 distinct reviewers.

After remediation and provenance closeout, **zero currently planned local
implementation or closeout tasks remain**. Four acceptance workstreams remain:
broader behavioral/empirical evaluation, actual source/engine verification,
institution-specific professional/control acceptance, and pilot/deployment
acceptance. Applying the workbook proposal is separate source maintenance.

No source workbook, live gateway, engine, institution approval, financial system or
deployment was changed. No commit, push, merge or release was performed. See the
[validation record](phase7-validation/README.md) for exact observations and limitations.
