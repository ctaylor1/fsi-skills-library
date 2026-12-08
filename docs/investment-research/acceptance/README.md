# Investment Research acceptance evidence

Use this workflow to prepare a review dossier for an exact institution, research
purpose, method and installed package version. It organizes evidence without
approving a method, institution, deployment or action.

For a human review, start with the [practitioner acceptance packet](../practitioner-acceptance/README.md),
which supplies a proposed pilot, independent review protocol, package/workflow
cards and blank evidence forms. Preparation does not close an acceptance gate.

## Create a dossier

Use Python 3.10 or newer and new output paths. First execute the installed package
checks with retained command observations:

```sh
python3 -B tools/run_ir_readiness_portable.py --output /private/tmp/ir-portable-new.json
python3 -B tools/check_ir_readiness.py --as-of 2026-11-05 --portable-report /private/tmp/ir-portable-new.json --output-directory /private/tmp/ir-dossier-new
```

The first command runs the 44-package software population: 42 research packages
and the two shared normalizer/comparator dependencies. It preserves command exits,
bounded output, timeout/runtime errors and package bytes before and after each
execution. The old `run_investment_research_portable.py` interface is unchanged;
its aggregate reports remain historical summaries, not proof under this new
snapshot/observation contract.

The second command defaults to all 42 research owners and unknown institutional
scope. With no supplied reviews it records 378 missing evidence cells: 42 packages
times nine repository release-gate types. Those are evidence cells, not 378 phases
or estimated review hours. A successful CLI exit means a dossier was saved and
read back; it does not mean its missing or negative findings passed acceptance.

Use repeatable `--package NAME` options to select a narrower IR population.
Shared owners cannot receive IR acceptance records. Supply `--scope FILE` and
`--records FILE` when actual scoped evidence is available. The
[scope template](scope-template.json), [empty review packet](review-records-template.json),
[record schema](receipt-schema.json) and [nine gate requirements](requirements.json)
define the inputs. The exact snapshot is saved with the dossier.

Scope fields may remain null when unknown. Floating aliases such as `latest`,
`current`, `all` and `default` are rejected. Use a precise subject and method
profile: an issuer, security, economy or public-finance entity must not be silently
substituted for another. Method-specific inapplicability needs an explicit reason,
not a generic `n/a` placeholder. Do not apply one blanket known scope to unrelated
methods; select packages sharing the actual review context.

## Review receipts

A receipt binds the selected package content hash, exact scope, reviewer assertion,
authority basis, review/effective/expiry dates, decision and rationale. Evidence
paths are relative to the review packet's directory and must identify retained
regular files with matching SHA-256 hashes and precise locators. Traversal and
symbolic links reject. Retain actual originals and record unresolved issues.

Missing receipts remain `not-supplied`; rejected decisions remain negative. Unknown,
changed, stale, future, conflicting or synthetic review evidence remains unresolved.
The checker never chooses a favorable latest record over a conflict. Even a complete
institutional-looking accepted receipt is `supplied-unverified`: a caller-supplied
reviewer name, authority basis or document hash does not authenticate the person,
source or decision. Original assertions remain in the saved dossier.

## Workflow measurements

Use `--observations FILE` with the [observation schema](observation-schema.json).
Bind the packet to the current snapshot and each run to a selected package hash,
scope, task family, task ID, observed date, baseline/with-skills condition and
complete/partial/blocked/failed outcome. Evidence paths are relative to the
observation packet's directory.

Record elapsed seconds, practitioner review minutes, rework minutes, exception
count, monetary cost and cost currency only when actually measured. Every field
must be present; use null for unmeasured values. Preserve genuine zero. Values must
be finite and nonnegative; exception counts must be integers. Cost amount and its
three-letter currency must both be supplied or both null. Retain the measurement
source and locator. A numerical field does not establish how a metric was measured.

Synthetic observations remain labeled synthetic. Matching institutional observations
remain supplied and unverified. The tool performs no cross-currency sums, imputed
costs, averages, baseline pairing or uplift inference. A representative comparison
requires a separately specified population, paired tasks, suitable reviewers and
measurement protocol. Scope-appropriate financial meaning and source fidelity still
require professional review.

## Evidence boundaries

Snapshot inventories include nine reviewed adapter definitions and 27 representative
request families. These counts do not prove their workflows executed. Likewise, the
206 declared cases without executable commands across the software population remain
not run by this runner. Historical request-family execution, the 54 intake responses,
fresh numerical cases and source-workbook reconciliation keep their separate evidence
and limits; they are not silently credited against these declarations.

The snapshot binds package contents, native/catalog versions, manifests, shared
contracts, registry definitions, evaluation contracts and the checker code. Changes
require fresh software evidence and review for the affected scope. Existing outputs
are never overwritten. An institution must separately authenticate evidence and
reviewers and decide whether applicable gates are satisfied.

Four external gate types remain: practitioner acceptance, institutional acceptance,
deployment readiness and authority for the specific action. No publication, trade,
model write, live-source access or activation is performed by this workflow.
